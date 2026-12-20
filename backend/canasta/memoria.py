"""Memoria de sesión del agente en Redis.

Qué se guarda (todo con vencimiento):
- cj:sesion:<id>:historial   últimos 12 mensajes de la conversación (24 h)
- cj:sesion:<id>:habitual    lista habitual confirmada por el usuario (30 días)
- cj:sesion:<id>:pendiente   lista que el agente propuso guardar y espera confirmación (10 min)
- cj:gasto:<fecha>           gasto del día en US$, compartido por todas las instancias (2 días)
- cj:limite:<ip>:<hora>      mensajes al agente por IP en la hora (1 h)

La conexión viene de REDIS_URL (secreto `redis-url` en Secret Manager). Sin REDIS_URL se usa una memoria
local equivalente (solo para desarrollo y pruebas: se pierde al reiniciar y no se comparte entre instancias).
"""
import json
import os
import time
from functools import lru_cache

HISTORIAL_MAX = 12
DIA, MES = 24 * 3600, 30 * 24 * 3600


class _RedisLocal:
    """Lo mínimo de Redis que usa la app, en memoria del proceso."""

    def __init__(self):
        self.datos: dict[str, tuple[object, float | None]] = {}

    def _vivo(self, clave):
        valor = self.datos.get(clave)
        if valor and valor[1] is not None and valor[1] < time.time():
            del self.datos[clave]
            return None
        return valor[0] if valor else None

    def get(self, clave):
        return self._vivo(clave)

    def set(self, clave, valor, ex=None):
        self.datos[clave] = (str(valor), time.time() + ex if ex else None)

    def delete(self, clave):
        self.datos.pop(clave, None)

    def incrbyfloat(self, clave, monto):
        nuevo = float(self._vivo(clave) or 0) + monto
        vence = self.datos.get(clave, (None, None))[1]
        self.datos[clave] = (str(nuevo), vence)
        return nuevo

    def incr(self, clave):
        return int(self.incrbyfloat(clave, 1))

    def expire(self, clave, segundos):
        if clave in self.datos:
            self.datos[clave] = (self.datos[clave][0], time.time() + segundos)

    def ping(self):
        return True


class Memoria:
    def __init__(self, cliente=None):
        self.r = cliente if cliente is not None else _RedisLocal()
        self.tipo = "redis" if cliente is not None else "local"

    # Conversación
    def historial(self, sesion: str) -> list[dict]:
        return json.loads(self.r.get(f"cj:sesion:{sesion}:historial") or "[]")

    def agregar(self, sesion: str, mensajes: list[dict]) -> None:
        historial = (self.historial(sesion) + mensajes)[-HISTORIAL_MAX:]
        self.r.set(f"cj:sesion:{sesion}:historial", json.dumps(historial, ensure_ascii=False), ex=DIA)

    def borrar_sesion(self, sesion: str) -> None:
        for parte in ("historial", "habitual", "pendiente"):
            self.r.delete(f"cj:sesion:{sesion}:{parte}")

    # Lista habitual (acción de escritura con confirmación)
    def habitual(self, sesion: str) -> list[str] | None:
        valor = self.r.get(f"cj:sesion:{sesion}:habitual")
        return json.loads(valor) if valor else None

    def proponer(self, sesion: str, lista: list[str]) -> None:
        self.r.set(f"cj:sesion:{sesion}:pendiente", json.dumps(lista, ensure_ascii=False), ex=600)

    def pendiente(self, sesion: str) -> list[str] | None:
        valor = self.r.get(f"cj:sesion:{sesion}:pendiente")
        return json.loads(valor) if valor else None

    def confirmar(self, sesion: str, si: bool) -> list[str] | None:
        """Solo aquí se escribe la lista habitual, y solo si la persona apretó Confirmar."""
        lista = self.pendiente(sesion)
        self.r.delete(f"cj:sesion:{sesion}:pendiente")
        if si and lista:
            self.r.set(f"cj:sesion:{sesion}:habitual", json.dumps(lista, ensure_ascii=False), ex=MES)
            return lista
        return None

    # Gasto y límite de uso
    def sumar_gasto(self, usd: float) -> float:
        clave = f"cj:gasto:{time.strftime('%Y-%m-%d')}"
        total = float(self.r.incrbyfloat(clave, usd))
        self.r.expire(clave, 2 * DIA)
        return total

    def gasto_hoy(self) -> float:
        return float(self.r.get(f"cj:gasto:{time.strftime('%Y-%m-%d')}") or 0)

    def contar_mensaje(self, ip: str) -> int:
        clave = f"cj:limite:{ip}:{time.strftime('%Y%m%d%H')}"
        n = int(self.r.incr(clave))
        if n == 1:
            self.r.expire(clave, 3600)
        return n


@lru_cache
def memoria() -> Memoria:
    url = os.environ.get("REDIS_URL")
    if not url:
        return Memoria()
    import redis
    return Memoria(redis.Redis.from_url(url_segura(url), decode_responses=True, socket_timeout=5))


def url_segura(url: str) -> str:
    """Upstash solo acepta conexiones cifradas: 'redis://...upstash.io' pasa a 'rediss://'."""
    url = url.strip()
    if url.startswith("redis://") and ".upstash.io" in url:
        return "rediss://" + url[len("redis://"):]
    return url
