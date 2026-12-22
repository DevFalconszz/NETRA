"""Catálogo (allowlist) de ações. Só o que está aqui pode ser executado; o app envia o **id da ação** e parâmetros
validados, nunca um endpoint, comando ou corpo livre.

Camadas de risco (docs/architecture/INTEGRACAO-PFSENSE-UNIFI.md):
- ``T1``: efeito pequeno e local; exige modo de interação, ação habilitada, senha e confirmação.
- ``T2``: alto impacto; além disso exige **digitar o nome exato do alvo** e tem limites mais rígidos.
Nunca existem: comando livre, desligar (halt), restaurar configuração, gerenciar usuários ou chaves.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ActionDef:
    id: str
    integration: str            # "unifi" | "pfsense"
    title: str
    tier: str                   # "T1" | "T2"
    impact: str
    params: tuple[str, ...]
    cooldown_seconds: int
    hourly_limit: int
    reversal: str
    verified: bool              # há verificação automática depois da ação?
    unvalidated: str | None = None   # aviso quando o formato do equipamento ainda não foi confirmado em campo


# Serviços do pfSense que podem ser reiniciados (nomes como o pfSense os informa).
PFSENSE_SERVICES = ("dhcpd", "unbound", "ntpd", "dpinger", "syslogd")

CATALOG: dict[str, ActionDef] = {a.id: a for a in (
    ActionDef("unifi.device.restart", "unifi", "Reiniciar dispositivo UniFi", "T2",
              "O dispositivo (e tudo que depende dele) fica offline por cerca de um minuto.",
              ("device_id",), 600, 3, "Volta sozinho; se não voltar, verifique energia e cabo no local.", True),
    ActionDef("unifi.port.powercycle", "unifi", "Ciclar energia (PoE) de uma porta", "T1",
              "O equipamento alimentado pela porta desliga e religa.",
              ("device_id", "port"), 120, 10, "Religa sozinho; nada a desfazer.", False),
    ActionDef("pfsense.service.restart", "pfsense", "Reiniciar serviço do pfSense", "T1",
              "O serviço fica indisponível por alguns segundos (DNS, DHCP, hora etc.).",
              ("service",), 120, 10, "Volta sozinho; confira o estado do serviço depois.", True,
              "Campos da API do pacote pfrest ainda não confirmados no seu pfSense."),
    ActionDef("pfsense.wol.send", "pfsense", "Enviar Wake-on-LAN pelo pfSense", "T1",
              "Envia um pacote para ligar o computador (precisa de Wake-on-LAN habilitado nele).",
              ("mac", "interface"), 60, 20, "Nada a desfazer; o computador pode ser desligado normalmente.", False),
    ActionDef("pfsense.system.reboot", "pfsense", "Reiniciar o pfSense (firewall)", "T2",
              "TODA a rede perde a internet por alguns minutos; o acesso remoto cai junto.",
              (), 3600, 2, "Volta sozinho; se não voltar, será preciso acesso físico ao equipamento.", True,
              "Endpoint e campos da API do pacote pfrest ainda não confirmados no seu pfSense."),
)}
