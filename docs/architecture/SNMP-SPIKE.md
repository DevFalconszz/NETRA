# ADP-05 — Avaliação sintética de SNMP genérico

**Resultado:** spike concluído; implementação de um adaptador SNMP real adiada. Não houve acesso à rede, consulta de OIDs, seleção de biblioteca, testes com agentes ou validação de equipamentos. Nenhuma versão ou fornecedor é declarado compatível.

## Experimento reproduzível

`server/app/adapters/snmp_spike.py` converte um valor **sintético** TimeTicks de 32 bits, expresso em centésimos de segundo, para segundos com aritmética decimal. `server/tests/test_snmp_spike.py` verifica zero, precisão, limite superior e rejeição de valores inválidos. Execute na raiz:

```bash
.venv/bin/python -m pytest server/tests/test_snmp_spike.py -q
```

O experimento não interpreta respostas SNMP, não executa polling e não integra o resultado às métricas do Core. Um contador de tempo de um agente pode reiniciar ou dar a volta; não é evidência de uptime do equipamento. O resultado do spike não autoriza tratar esse valor como métrica canônica `uptime`.

## Avaliação

O contrato [read-only](../../server/app/adapters/contracts.py) e seu executor permitem prever uma implementação separada, mas a normalização, identidade e limites precisam de decisão e testes para cada fonte. Foram consideradas três opções:

1. **Adaptador genérico de rede agora:** adiado; não há laboratório autorizado nem validação de credenciais, timeouts reais, identificação de fonte e mapeamento de dados.
2. **Implementação própria do protocolo:** descartada para este spike; ampliaria a superfície de segurança e manutenção sem evidência de necessidade.
3. **Avaliação offline limitada:** escolhida; prova apenas a conversão de um tipo, com escopo e limitações explícitos.

Antes de uma implementação real são necessários: seleção e auditoria de biblioteca e dependências; política de versão e autenticação SNMP, privilégios mínimos e gestão segura de segredos; escopo de destinos autorizado; limites de timeout, concorrência, tamanho de resposta e repetição; normalização por fornecedor; testes de erros e integração em laboratório autorizado. Uma resposta ausente não equivale a zero ou a equipamento fora do ar. Escrita SNMP e descoberta automática não estão autorizadas por este spike.

`ADP-05` significa **avaliação concluída**, não implementação operacional. `ADP-06` (descoberta) e integrações reais permanecem tarefas independentes.
