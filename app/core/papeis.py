"""Papéis (níveis de acesso) dos usuários.

Os valores são os mesmos que o front-end já usa em `ProtectedRoute roles={['admin']}`.
"""

PAPEL_CLIENTE = "client"
PAPEL_ADMIN = "admin"

# Único conjunto aceito pelo modelo Usuario (qualquer outro valor é recusado).
PAPEIS_VALIDOS = (PAPEL_CLIENTE, PAPEL_ADMIN)
