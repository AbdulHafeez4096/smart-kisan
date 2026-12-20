
from flask_login import UserMixin
from app.database import get_db_connection


class User(UserMixin):

    def __init__(
        self,
        id,
        name,
        email,
        phone,
        password_hash,
        role,
        language,
        province,
        district,
        is_active
    ):
        self.id = id
        self.name = name
        self.email = email
        self.phone = phone
        self.password_hash = password_hash
        self.role = role
        self.language = language
        self.province = province
        self.district = district
        self._is_active = bool(is_active)

    @property
    def is_active(self):
        return self._is_active

    @staticmethod
    def from_row(row):
        if row is None:
            return None

        return User(
    id=row['id'],
    name=row['name'],
    email=row['email'],
    phone=row['phone'],
    password_hash=row['password_hash'],
    role=row['role'],
    language=row['language'],
    province=row['province'],
    district=row['district'],
    is_active=row['is_active']
)

    @staticmethod
    def get_by_id(user_id):
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                """
                SELECT id, name, email, phone, password_hash,
                       role, language, province, district, is_active
                FROM users
                WHERE id = %s
                """,
                (user_id,)
            )

            return User.from_row(cursor.fetchone())

        finally:
            cursor.close()
            connection.close()



    @staticmethod
    def get_by_identifier(identifier):
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                """
                SELECT id, name, email, phone, password_hash,
                       role, language, province, district, is_active
                FROM users
                WHERE email = %s OR phone = %s
                LIMIT 1
                """,
                (identifier, identifier)
            )

            return User.from_row(cursor.fetchone())

        finally:
            cursor.close()
            connection.close()
