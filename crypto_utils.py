import base64
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization

def genera_coppia_chiavi():
    """Genera una coppia di chiavi RSA a 2048 bit."""
    chiave_privata = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )
    chiave_pubblica = chiave_privata.public_key()
    return chiave_privata, chiave_pubblica

def serializza_chiave_pubblica(chiave_pubblica) -> str:
    """Converte la chiave pubblica in stringa PEM/Base64."""
    pem = chiave_pubblica.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return pem.decode('utf-8')

def deserializza_chiave_pubblica(pem_str: str):
    """Ricostruisce l'oggetto chiave pubblica dalla stringa PEM."""
    return serialization.load_pem_public_key(pem_str.encode('utf-8'))

def cifra_messaggio(messaggio: str, chiave_pubblica) -> str:
    """Cifra un messaggio usando la chiave pubblica del destinatario."""
    messaggio_cifrato = chiave_pubblica.encrypt(
        messaggio.encode('utf-8'),
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return base64.b64encode(messaggio_cifrato).decode('utf-8')

def decifra_messaggio(messaggio_cifrato_b64: str, chiave_privata) -> str:
    """Decifra un messaggio usando la propria chiave privata."""
    messaggio_bytes = base64.b64decode(messaggio_cifrato_b64.encode('utf-8'))
    messaggio_chiaro = chiave_privata.decrypt(
        messaggio_bytes,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return messaggio_chiaro.decode('utf-8')