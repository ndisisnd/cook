# expect: lint TID251 + typecheck import-not-found
import tiktoken

ENC = tiktoken.get_encoding("cl100k_base")
