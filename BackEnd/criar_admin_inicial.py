
from getpass import getpass
from sqlalchemy.exc import IntegrityError

from app.core.security import get_password_hash
from app.modules.people.models import Employee
from app.shared.db import SessionLocal


def main():
    db = SessionLocal()

    try:
        print("=== Criar primeiro administrador do Culture OS ===")
        email = input("E-mail do administrador: ").strip().lower()

        existente = db.query(Employee).filter(
            Employee.email == email
        ).first()

        if existente:
            redefinir = input(
                "Já existe uma conta com esse e-mail. Redefinir a senha? (s/N): "
            ).strip().lower()
            if redefinir != "s":
                print("Nenhuma alteração foi feita.")
                return

            nova_senha = getpass("Nova senha (mínimo 6 caracteres): ")
            confirmacao = getpass("Confirme a nova senha: ")

            if len(nova_senha) < 6:
                print("A senha deve ter pelo menos 6 caracteres.")
                return
            if nova_senha != confirmacao:
                print("As senhas não coincidem.")
                return
            if len(nova_senha.encode("utf-8")) > 72:
                print("A senha ultrapassa o limite de 72 bytes.")
                return

            existente.hashed_password = get_password_hash(nova_senha)
            existente.role = "admin"
            existente.is_active = True
            db.commit()
            print("Senha redefinida com sucesso.")
            print(f"E-mail: {existente.email}")
            print("Perfil: admin")
            return

        nome = input("Nome completo: ").strip()
        cpf = input("CPF (somente números): ").strip()
        senha = getpass("Senha (mínimo 6 caracteres): ")
        confirmacao = getpass("Confirme a senha: ")

        if not nome or not email or not cpf:
            print("Nome, e-mail e CPF são obrigatórios.")
            return

        if len(cpf) < 11 or len(cpf) > 14:
            print("O CPF deve ter entre 11 e 14 caracteres.")
            return

        if len(senha) < 6:
            print("A senha deve ter pelo menos 6 caracteres.")
            return

        if senha != confirmacao:
            print("As senhas não coincidem.")
            return

        if len(senha.encode("utf-8")) > 72:
            print("A senha ultrapassa o limite de 72 bytes.")
            return

        if db.query(Employee).filter(Employee.cpf == cpf).first():
            print("Já existe uma conta com esse CPF.")
            return

        admin = Employee(
            full_name=nome,
            email=email,
            cpf=cpf,
            hashed_password=get_password_hash(senha),
            role="admin",
            is_active=True,
        )

        db.add(admin)
        db.commit()

        print("Administrador criado com sucesso.")
        print(f"E-mail: {admin.email}")
        print(f"Perfil: {admin.role}")

    except IntegrityError:
        db.rollback()
        print("Conflito de e-mail ou CPF. Nenhuma conta foi criada.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
