from peewee import Model, MySQLDatabase

db = MySQLDatabase(
    "empresa_exemplo",
    user="root",
    password="root",
    host="localhost",
    port=3306,
)


class BaseModel(Model):
    class Meta:
        database = db
