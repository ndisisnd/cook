# expect: lint TID251 + typecheck import-not-found
from passlib.context import CryptContext

PWD = CryptContext(schemes=["bcrypt"])
