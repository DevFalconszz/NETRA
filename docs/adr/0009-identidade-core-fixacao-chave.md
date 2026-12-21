> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Arquitetura](../architecture/README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [ADRs](README.md)

# ADR 0009 — Identidade do Core por fixação da chave pública

- **Status:** Aceito; implementado no Core e no app e verificado de ponta a ponta na JVM; fluxo no aparelho pendente.
- **Decisão relacionada:** `ARCH-13`, `MOB-13`, [ADR 0007](0007-master-client.md).

## Contexto

O Core fica em rede privada, muitas vezes acessado por IP ou nome local, onde não há autoridade certificadora pública. Exigir que o operador instale uma CA no celular amplia o risco (a CA passa a valer para qualquer site) e é inviável em release. O app precisa ter certeza de que fala com **o seu Core** antes de enviar usuário e senha.

## Decisão

1. O Core usa um certificado autoassinado (EC P-256) gerado localmente por `python -m app.tls_setup`. A **identidade** é o SHA-256 do SubjectPublicKeyInfo (SPKI) da chave pública, exibido em hexadecimal agrupado (`AB:CD:…`, 32 bytes).
2. No cadastro, o app faz **apenas o handshake TLS**, sem enviar credenciais nem requisições, lê a impressão digital e a mostra. O operador compara com a exibida no console do computador do Core e confirma. A comparação humana é o ponto de confiança.
3. Confirmada, a impressão digital é guardada junto à URL, cifrada com a chave do Keystore ([ADR 0003](0003-autenticacao-sessao-opaca.md)). Toda conexão posterior com esse perfil só é aceita se a chave pública do servidor produzir exatamente essa impressão; CA, validade e nome do certificado **não** substituem a fixação nesse modo.
4. Renovar o certificado mantendo a chave (`--renew`) preserva a identidade. **Trocar a chave** produz outra impressão digital: o app recusa a conexão e exige nova confirmação explícita, com aviso de que pode indicar substituição do servidor.
5. Perfis sem fixação continuam usando a validação padrão do Android (CA pública).

## Consequências

- Proteção contra interceptação após o cadastro sem instalar CA no aparelho. O handshake prova posse da chave privada.
- **Risco residual:** se o operador confirmar sem comparar, ou se houver interceptação durante o primeiro cadastro, a identidade errada é fixada. A interface deve tornar a comparação obrigatória e clara.
- A perda da chave privada do Core exige novo cadastro em todos os celulares. Backup e permissões da chave são responsabilidade do operador (arquivo `0600`; no Windows, ACL do diretório).
- Não cobre acesso remoto: o gateway ([ADR 0006](0006-gateway-acesso-remoto.md)) terá política própria (certificado público ou fixação do gateway).

## Alternativas

| Alternativa | Por que não |
|:--|:--|
| Instalar CA própria no celular | Confiança ampla demais; atrito e risco. |
| Fixar o certificado inteiro | Quebra a cada renovação mesmo mantendo a chave. |
| Aceitar qualquer certificado | Elimina a identidade; rejeitado em ADR 0007. |
| QR com a impressão digital | Útil como conveniência futura, mas QR não prova identidade (ADR 0007). |
