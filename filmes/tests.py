import json
from io import StringIO

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Favorito, Filme


class CatalogoInicialTests(TestCase):
    def test_migrate_carrega_todos_os_filmes_do_json(self):
        with open(settings.BASE_DIR / "filmes.json", encoding="utf-8") as arquivo:
            titulos_json = {item["nome"] for item in json.load(arquivo)}

        titulos_api = {f["titulo"] for f in APIClient().get("/api/filmes/").data}
        self.assertEqual(titulos_api, titulos_json)


class ViceFlixTests(TestCase):
    def setUp(self):
        self.api = APIClient()
        # Cada teste parte de um catálogo vazio (a migração 0002 já carregou o filmes.json)
        Filme.objects.all().delete()
        self.filme_sci_fi = Filme.objects.create(
            titulo="Matrix",
            sinopse="Realidade simulada por máquinas.",
            genero="Ficção Científica",
            ano_lancamento=1999,
            imagem="https://image.tmdb.org/t/p/w500/lDqMDI3xpbB9UQRyeXfei0MXhqb.jpg",
        )
        self.filme_drama = Filme.objects.create(
            titulo="Cidade de Deus",
            sinopse="História ambientada no Rio de Janeiro.",
            genero="Drama",
            ano_lancamento=2002,
            imagem="https://image.tmdb.org/t/p/w500/k7eYdWvhYQyRQoU2TB2A2Xu2TfD.jpg",
        )

    def test_cadastro_usuario_com_sucesso_e_hash_seguro(self):
        resposta = self.api.post(
            "/api/cadastro/",
            {
                "nome": "Ana Clara",
                "email": "ana@viceflix.com",
                "password": "SenhaForte123!",
                "confirmacao_senha": "SenhaForte123!",
            },
            format="json",
        )
        self.assertEqual(resposta.status_code, 201, resposta.data)
        usuario = User.objects.get(email="ana@viceflix.com")
        self.assertEqual(usuario.first_name, "Ana Clara")
        self.assertNotEqual(usuario.password, "SenhaForte123!")
        self.assertTrue(usuario.check_password("SenhaForte123!"))

    def test_cadastro_bloqueia_email_duplicado_e_senhas_divergentes(self):
        User.objects.create_user(
            username="ana",
            email="ana@viceflix.com",
            password="SenhaForte123!",
        )
        resp_duplicado = self.api.post(
            "/api/cadastro/",
            {
                "nome": "Outra Ana",
                "email": "ANA@viceflix.com",
                "password": "SenhaForte123!",
            },
            format="json",
        )
        self.assertEqual(resp_duplicado.status_code, 400)

        resp_senha = self.api.post(
            "/api/cadastro/",
            {
                "nome": "Carlos",
                "email": "carlos@viceflix.com",
                "password": "SenhaForte123!",
                "confirmacao_senha": "Diferente123!",
            },
            format="json",
        )
        self.assertEqual(resp_senha.status_code, 400)

    def test_login_jwt_por_email_ou_username(self):
        User.objects.create_user(
            username="marcos_cine",
            email="marcos@viceflix.com",
            password="SenhaForte123!",
            first_name="Marcos",
        )

        resp_email = self.api.post(
            "/api/login/",
            {"email": "marcos@viceflix.com", "password": "SenhaForte123!"},
            format="json",
        )
        self.assertEqual(resp_email.status_code, 200, resp_email.data)
        self.assertIn("access", resp_email.data)
        self.assertIn("refresh", resp_email.data)

        resp_username = self.api.post(
            "/api/login/",
            {"username": "marcos_cine", "password": "SenhaForte123!"},
            format="json",
        )
        self.assertEqual(resp_username.status_code, 200, resp_username.data)
        self.assertIn("access", resp_username.data)

        resp_invalido = self.api.post(
            "/api/login/",
            {"email": "marcos@viceflix.com", "password": "Errada!"},
            format="json",
        )
        self.assertEqual(resp_invalido.status_code, 401)

    def test_listagem_filtro_e_detalhamento_de_filmes_publicos(self):
        resp_lista = self.api.get("/api/filmes/")
        self.assertEqual(resp_lista.status_code, 200)
        self.assertEqual(len(resp_lista.data), 2)

        resp_titulo = self.api.get("/api/filmes/?titulo=matrix")
        self.assertEqual(resp_titulo.status_code, 200)
        self.assertEqual(len(resp_titulo.data), 1)
        self.assertEqual(resp_titulo.data[0]["titulo"], "Matrix")

        resp_genero = self.api.get("/api/filmes/?genero=drama")
        self.assertEqual(resp_genero.status_code, 200)
        self.assertEqual(len(resp_genero.data), 1)
        self.assertEqual(resp_genero.data[0]["titulo"], "Cidade de Deus")

        resp_busca = self.api.get("/api/filmes/?search=Ficção")
        self.assertEqual(resp_busca.status_code, 200)
        self.assertEqual(len(resp_busca.data), 1)

        resp_detalhe = self.api.get(f"/api/filmes/{self.filme_sci_fi.id}/")
        self.assertEqual(resp_detalhe.status_code, 200)
        self.assertEqual(resp_detalhe.data["titulo"], "Matrix")

    def test_favoritos_bloqueia_acesso_nao_autenticado(self):
        self.assertEqual(self.api.get("/api/favoritos/").status_code, 401)
        self.assertEqual(
            self.api.post(
                "/api/favoritos/", {"filme": self.filme_sci_fi.id}, format="json"
            ).status_code,
            401,
        )
        self.assertEqual(self.api.delete("/api/favoritos/1/").status_code, 401)

    def test_fluxo_favoritos_ignora_usuario_id_e_bloqueia_duplicidade(self):
        usuario_a = User.objects.create_user(
            username="user_a", email="a@viceflix.com", password="SenhaForte123!"
        )
        usuario_b = User.objects.create_user(
            username="user_b", email="b@viceflix.com", password="SenhaForte123!"
        )

        login_a = self.api.post(
            "/api/login/",
            {"email": "a@viceflix.com", "password": "SenhaForte123!"},
            format="json",
        )
        self.api.credentials(HTTP_AUTHORIZATION="Bearer " + login_a.data["access"])

        # Mesmo enviando usuario_id de outro usuário no body, deve associar ao usuário do JWT
        resp_criar = self.api.post(
            "/api/favoritos/",
            {"filme": self.filme_sci_fi.id, "usuario_id": usuario_b.id},
            format="json",
        )
        self.assertEqual(resp_criar.status_code, 201, resp_criar.data)
        self.assertEqual(resp_criar.data["filme"]["titulo"], "Matrix")
        favorito_a = Favorito.objects.get(id=resp_criar.data["id"])
        self.assertEqual(favorito_a.usuario, usuario_a)

        # Bloqueia favoritar o mesmo filme duas vezes
        resp_duplicado = self.api.post(
            "/api/favoritos/",
            {"filme_id": self.filme_sci_fi.id},
            format="json",
        )
        self.assertEqual(resp_duplicado.status_code, 400)

        # Usuário B não vê favoritos do Usuário A e não consegue excluí-los
        Favorito.objects.create(usuario=usuario_b, filme=self.filme_drama)
        self.api.force_authenticate(user=usuario_b)
        resp_lista_b = self.api.get("/api/favoritos/")
        self.assertEqual(resp_lista_b.status_code, 200)
        self.assertEqual(len(resp_lista_b.data), 1)
        self.assertEqual(resp_lista_b.data[0]["filme"]["titulo"], "Cidade de Deus")

        resp_delete_outro = self.api.delete(f"/api/favoritos/{favorito_a.id}/")
        self.assertEqual(resp_delete_outro.status_code, 404)
        self.assertTrue(Favorito.objects.filter(id=favorito_a.id).exists())

        # Usuário A consegue remover seu próprio favorito
        self.api.force_authenticate(user=usuario_a)
        resp_delete_proprio = self.api.delete(f"/api/favoritos/{favorito_a.id}/")
        self.assertEqual(resp_delete_proprio.status_code, 204)
        self.assertFalse(Favorito.objects.filter(id=favorito_a.id).exists())

    def test_filme_expoe_duracao_e_nota(self):
        filme = Filme.objects.create(
            titulo="Ponyo",
            sinopse="Uma peixinha que sonha em ser humana.",
            genero="Animação",
            ano_lancamento=2006,
            imagem="https://m.media-amazon.com/images/I/61ry7KsRfIS._AC_SL1000_.jpg",
            duracao="2.3 horas",
            nota=3,
        )
        resposta = self.api.get(f"/api/filmes/{filme.id}/")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["duracao"], "2.3 horas")
        self.assertEqual(resposta.data["nota"], 3)

    def test_rotas_do_app_mobile_cadastro_token_e_filmes(self):
        resposta = self.api.post(
            "/api/usuarios/cadastro/",
            {
                "username": "vice_fan",
                "nome": "vice_fan",
                "email": "vice@viceflix.com",
                "password": "SenhaForte123!",
                "confirmacao_senha": "SenhaForte123!",
            },
            format="json",
        )
        self.assertEqual(resposta.status_code, 201, resposta.data)
        self.assertEqual(resposta.data["username"], "vice_fan")

        resp_token = self.api.post(
            "/api/token/",
            {"username": "vice_fan", "password": "SenhaForte123!"},
            format="json",
        )
        self.assertEqual(resp_token.status_code, 200, resp_token.data)
        self.assertIn("access", resp_token.data)
        self.assertEqual(resp_token.data["user"]["username"], "vice_fan")

        resp_token_email = self.api.post(
            "/api/token/",
            {"username": "vice@viceflix.com", "password": "SenhaForte123!"},
            format="json",
        )
        self.assertEqual(resp_token_email.status_code, 200, resp_token_email.data)

        resp_invalido = self.api.post(
            "/api/token/",
            {"username": "vice_fan", "password": "errada"},
            format="json",
        )
        self.assertEqual(resp_invalido.status_code, 401)

        resp_filmes = self.api.get("/api/filmes/")
        self.assertEqual(resp_filmes.status_code, 200)

    def test_comando_popular_filmes_carrega_todos_os_filmes_do_json(self):
        with open(settings.BASE_DIR / "filmes.json", encoding="utf-8") as arquivo:
            filmes_json = json.load(arquivo)

        call_command("popular_filmes", stdout=StringIO())

        self.assertGreaterEqual(Filme.objects.count(), 10)
        for item in filmes_json:
            filme = Filme.objects.get(titulo=item["nome"])
            self.assertEqual(filme.ano_lancamento, int(item["ano de lançamento"]))
            self.assertEqual(filme.duracao, item["duração"])
            self.assertEqual(filme.nota, int(item["nota"]))
            self.assertEqual(filme.imagem, item["imagem"])
            self.assertTrue(filme.sinopse)
            self.assertTrue(filme.genero)

        # Os filmes do JSON ficam disponíveis na API usada pelo frontend e pelo mobile
        titulos_api = {f["titulo"] for f in self.api.get("/api/filmes/").data}
        self.assertTrue({item["nome"] for item in filmes_json} <= titulos_api)

    def test_comando_popular_filmes_e_idempotente(self):
        call_command("popular_filmes", stdout=StringIO())
        total_apos_primeira = Filme.objects.count()

        call_command("popular_filmes", stdout=StringIO())
        self.assertEqual(Filme.objects.count(), total_apos_primeira)
