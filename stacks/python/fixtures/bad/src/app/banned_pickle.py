# expect: lint TID251 + lint S301
import pickle


def load(data: bytes) -> object:
    return pickle.loads(data)
