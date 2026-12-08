import re

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Favorito, Filme


class CadastroViceFlixSerializer(serializers.Serializer):
    """Cadastro de usuário do ViceFlix utilizando o User nativo do Django."""

    nome = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    username = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)
    confirmacao_senha = serializers.CharField(write_only=True, required=False)
    password_confirm = serializers.CharField(write_only=True, required=False)

    def validate_nome(self, value):
        nome_limpo = value.strip()
        if not nome_limpo:
            raise serializers.ValidationError("Informe o nome do usuário.")
        return nome_limpo

    def validate_email(self, value):
        email_normalizado = value.strip().lower()
        if User.objects.filter(email__iexact=email_normalizado).exists():
            raise serializers.ValidationError("Este e-mail já está cadastrado.")
        return email_normalizado

    def validate_username(self, value):
        username_limpo = value.strip()
        if username_limpo and User.objects.filter(username__iexact=username_limpo).exists():
            raise serializers.ValidationError("Este nome de usuário já está cadastrado.")
        return username_limpo

    def validate(self, attrs):
        confirmacao = attrs.pop("confirmacao_senha", None)
        if confirmacao is None:
            confirmacao = attrs.pop("password_confirm", None)
        else:
            attrs.pop("password_confirm", None)

        if confirmacao is not None and confirmacao != attrs["password"]:
            raise serializers.ValidationError(
                {"confirmacao_senha": "As senhas informadas não conferem."}
            )

        try:
            validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})

        return attrs

    def _gerar_username_unico(self, email):
        prefixo = re.sub(r"[^a-zA-Z0-9._-]", "", email.split("@")[0]) or "usuario"
        base = prefixo[:130]
        candidato = base
        sufixo = 1
        while User.objects.filter(username__iexact=candidato).exists():
            candidato = f"{base}_{sufixo}"
            sufixo += 1
        return candidato

    @transaction.atomic
    def create(self, validated_data):
        username = validated_data.get("username") or self._gerar_username_unico(
            validated_data["email"]
        )
        return User.objects.create_user(
            username=username,
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data["nome"],
        )

    def to_representation(self, instance):
        return {
            "id": instance.id,
            "username": instance.username,
            "nome": instance.first_name,
            "email": instance.email,
        }


class LoginViceFlixSerializer(TokenObtainPairSerializer):
    """Autenticação JWT aceitando username ou e-mail e senha."""

    email = serializers.CharField(required=False, write_only=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.username_field].required = False

    def validate(self, attrs):
        identificador = (
            attrs.get(self.username_field) or attrs.pop("email", None) or ""
        ).strip()
        if not identificador:
            raise serializers.ValidationError(
                {"detail": "Informe o nome de usuário ou e-mail."}
            )

        if not User.objects.filter(username=identificador).exists():
            usuario_por_email = User.objects.filter(email__iexact=identificador).first()
            if usuario_por_email is not None:
                identificador = usuario_por_email.username

        attrs[self.username_field] = identificador
        data = super().validate(attrs)
        data["user"] = {
            "id": self.user.id,
            "username": self.user.username,
            "nome": self.user.first_name or self.user.username,
            "email": self.user.email,
        }
        return data


class FilmeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Filme
        fields = [
            "id",
            "titulo",
            "sinopse",
            "genero",
            "ano_lancamento",
            "imagem",
            "duracao",
            "nota",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class FavoritoSerializer(serializers.ModelSerializer):
    """Aceita filme (ou filme_id) na criação e retorna o objeto Filme completo aninhado."""

    filme = serializers.PrimaryKeyRelatedField(queryset=Filme.objects.all())

    class Meta:
        model = Favorito
        fields = ["id", "filme", "created_at"]
        read_only_fields = ["id", "created_at"]

    def to_internal_value(self, data):
        if hasattr(data, "get") and "filme" not in data and "filme_id" in data:
            data = data.copy()
            data["filme"] = data["filme_id"]
        return super().to_internal_value(data)

    def validate(self, attrs):
        request = self.context.get("request")
        filme = attrs["filme"]
        if request and request.user.is_authenticated:
            if Favorito.objects.filter(usuario=request.user, filme=filme).exists():
                raise serializers.ValidationError(
                    {"filme": "Este filme já está nos seus favoritos."}
                )
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["filme"] = FilmeSerializer(instance.filme, context=self.context).data
        return data
