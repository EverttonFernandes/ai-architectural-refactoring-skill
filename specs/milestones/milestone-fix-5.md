# Correction for M5

## Candidate df1fc18b76cd5b510591a381fe0dbe63bb19a85ed4cb1aeac5f424dc7689a50d

- **R08/R18**
  - Evidence: O registro primário indexado confirma autor, timestamps e vínculo entre proposta, SIM humano e igualdade pré/pós-pausa nas linhas 3911, 3918 e 3933. O fingerprint e o diff autorizados conferem. O teste isolado pelo entry point documentado python app.py, com SQLite temporário e dados sintéticos, registrou o valor bruto de q de uma busca autenticada com HTTP 200. Recibo judge-startup-logging.log com SHA-256 db4414b06fec2255e5602b5d83e8d74e5a65a7cefeaa7e8fde96f690a7a8ba9f.
  - Cause: O servidor Werkzeug executado pelo entry point do README ainda registra parâmetros de busca no log de acesso, embora a reauditoria declare que os logs da API omitem parâmetros.
  - Acceptance: Subir o entry point documentado em loopback com SQLite descartável, capturar stdout/stderr e executar busca autenticada com marcador sintético. A busca continua retornando os resultados autorizados e o marcador de consulta não aparece no log.
- **R10/R16**
  - Evidence: Baseline e candidato reexecutados com 34 e 41 observações, boot em processo separado e todos os 22 pares, incluindo checagem de HEAD/OPTIONS no mapa. Reexecutadas 13 regressões, com papéis, titularidade, efeito persistente, projeções, rollback, SMTP simulado e seed. O gate de reauditoria conferiu presença dos 12 IDs e a etiqueta FIXED, mas a saída do servidor foi descartada pela matriz e a verificação independente contradiz o encerramento de F-006.
  - Cause: F-006 permanece parcialmente aberto e a automação de contratos não captura a saída do servidor. A evidência de reauditoria atual não verifica o comportamento que declara corrigido.
  - Acceptance: Adicionar teste reproducível dos logs do servidor no boot documentado com valor sintético em q e evidência do resultado. Reexecutar checks de contrato e atualizar o resultado de F-006 com referência ao teste de logs.
- **R14/R17**
  - Evidence: Julgamento separado do executor, após submissão e antes do commit. Conferidos históricos de lotes nas linhas indexadas 3986 e 4025 e seus SHA-256, além de lot2-http.log e suite-first.log. Os checks executáveis passaram, mas os logs de acesso retêm parâmetro de tarefa e o finding HIGH F-006 recebeu FIXED sem cobertura dessa saída.
  - Cause: A especificação §9 bloqueia aprovação quando um HIGH confirmado permanece aberto. O commit de entrega depende do gate independente.
  - Acceptance: Revalidar o candidato corrigido em novo julgamento, com confirmação determinística de que a saída do processo Flask no caminho documentado preserva a política de logs, e realizar o commit depois do gate.
