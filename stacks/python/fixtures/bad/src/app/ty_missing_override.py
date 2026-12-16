# expect: typecheck missing-override-decorator
class Base:
    def name(self) -> str:
        return "base"


class Child(Base):
    def name(self) -> str:
        return "child"
