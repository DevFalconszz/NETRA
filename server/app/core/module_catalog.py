"""Catálogo interno de módulos planejados; não carrega plugins nem expõe API."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleDescriptor:
    id: str
    name: str
    description: str
    dependencies: tuple[str, ...] = ("inventory",)
    implementation_status: str = "planned"
    version: str | None = None


# Inventário é um serviço compartilhado, não um módulo independente.
MODULES = (
    ModuleDescriptor("power_manager", "Power Manager", "Estado e energia supervisionada."),
    ModuleDescriptor("topology", "Topology", "Evidências de conexões físicas e lógicas."),
    ModuleDescriptor("switch_manager", "Switch Manager", "Observabilidade de switches e interfaces."),
    ModuleDescriptor("firewall_manager", "Firewall Manager", "Observabilidade de firewalls e roteadores."),
    ModuleDescriptor("network_diagnostics", "Network Diagnostics", "Resultados de diagnósticos autorizados."),
    ModuleDescriptor("sentinel", "Sentinel", "Telemetria, alertas e incidentes."),
    ModuleDescriptor("wifi_manager", "Wi-Fi Manager", "Observabilidade de redes sem fio."),
    ModuleDescriptor("hardware_monitor", "Hardware Monitor", "Recursos e estado de equipamentos."),
    ModuleDescriptor("service_manager", "Service Manager", "Disponibilidade e dependências de serviços."),
    ModuleDescriptor("backup_configuration", "Backup & Configuration", "Registros de configuração e recuperação."),
    ModuleDescriptor("operations_center", "Operations Center", "Visão consolidada de dados autorizados."),
    ModuleDescriptor("intelligence", "NETRA Intelligence", "Contexto e recomendações em modo leitura."),
)


def get_module(module_id: str) -> ModuleDescriptor | None:
    return next((module for module in MODULES if module.id == module_id), None)
