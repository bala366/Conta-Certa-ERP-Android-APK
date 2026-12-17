# Conta Certa ERP V053 para Android

Projeto offline para Android 8 ou superior, com WebView atualizado. Celulares e tablets ARM de 32 ou 64 bits e emulador x86_64. Não há banco de clientes no projeto. Não envie bancos, backups, PDFs, senhas ou arquivos de chave para o repositório.

## Gerar o APK no GitHub

1. Extraia o pacote no Windows. Crie um repositório privado em https://github.com/new com o nome Conta-Certa-ERP-Android. Se já houver outro projeto, mantenha os repositórios separados.
2. Para instalar a versão de uso diário, faça a configuração da chave descrita abaixo antes de subir o projeto. Sem a chave, o workflow cria Conta_Certa_V053_TESTE.apk, com assinatura temporária e aplicativo separado. Use dados fictícios nesse modo. Outra execução de teste gera uma assinatura diferente.
3. Na raiz do repositório envie a pasta projeto inteira e este README. Confira que aparece projeto/app/build.gradle. Pelo navegador, use Add file > Upload files. Não envie o ZIP fechado. O upload pelo navegador pode ignorar pastas com ponto.
4. Confira .github/workflows/android.yml na raiz. Se estiver ausente use Add file > Create new file com esse caminho, cole o único YAML fornecido e confirme em Commit changes. Não crie outro workflow.
5. Em Actions selecione Conta Certa ERP V053. A compilação inicia no envio para main ou master. Para repetir, use Run workflow. Na execução concluída, em Artifacts, baixe Conta-Certa-V053 e extraia o APK.
6. Instale Conta_Certa_V053.apk no Android. Nas próximas versões use a mesma chave, mesmo identificador e código de versão maior. Instale como atualização. Se o Android pedir desinstalação, pare e faça backup antes de investigar a assinatura.

## Configurar a assinatura uma vez

No Windows execute projeto/CHAVE_WINDOWS.bat. Ele cria um certificado local ou reutiliza a chave já criada nesse usuário, e copia o segredo para a área de transferência. Use somente um dos computadores para criar a chave. No repositório acesse Settings > Secrets and variables > Actions > New repository secret. Em Name escreva CONTA_CERTA_CHAVE e em Secret cole o conteúdo copiado. Salve e limpe a área de transferência. Nunca cole o segredo no código, no chat ou na descrição do repositório. Guarde cópia privada protegida de %LOCALAPPDATA%\ContaCertaERP_Assinatura\CHAVE_PRIVADA_NAO_PUBLICAR.txt. Ele contém a chave e a senha. Restrinja quem pode alterar os workflows. Se o Windows bloquear a geração, não use dados reais na versão de teste.

## Preservar os dados do computador

1. Em cada computador faça backup e feche o ERP. No Windows pressione Win + R e digite %LOCALAPPDATA%\ContaCertaV052_Atualizacao. Se ainda usar V051 entre em %LOCALAPPDATA%\ContaCertaV051_Atualizacao.
2. Execute EXPORTAR_BASE_ATUAL.bat e confirme S. O ZIP fica em %LOCALAPPDATA%\ContaCertaERP\Exportacoes. Use o ZIP de DADOS com dados/conta_certa.db. Não use o ZIP do instalador nem o do GitHub.
3. Transfira o arquivo de forma privada por cabo USB para o aparelho. No app escolha Minhas bases > Importar ZIP ou banco .db. Nomeie a cópia como Desktop ou Notebook e confira saldos, clientes, produtos e vendas. Importe somente arquivos seus. Limite de 1 GB por banco. Reserve espaço para a cópia, importação e backup.
4. Cada importação cria uma base separada. Toque no nome no topo para alternar entre elas. Não há sincronização, mesclagem ou envio automático de volta ao Windows. Eleja uma base principal para novos lançamentos. O backup Android serve para restaurar no aplicativo em outra base. Não substitua o banco do Windows pelo arquivo do Android.
5. Use Exportar backup ZIP e guarde fora do aparelho. Os arquivos exportados contêm informações privadas e não têm senha. Confira o backup importando uma cópia de teste antes de desinstalar ou limpar dados. A troca de TESTE para a versão definitiva exige exportar e importar se quiser transferir lançamentos.

## Funções disponíveis

Visão geral, cadastro de clientes e produtos, estoque, venda com vários itens, fiado, pagamento e saldo por cliente. Venda a prazo abre título a receber. Venda fiada movimenta o razão do fiado. Não registre a mesma venda pelas duas opções. O estoque precisa cobrir os itens. Novas vendas usam a data atual do aparelho.

Ao salvar uma venda a prazo ou fiado, confira o vencimento e os dados para gerar PDF. Pagamentos permitem recibo e, quando há saldo, promissória do restante. Evite duplicar títulos. Recolha e cancele o original anterior antes de substituir. Imprima e colha a assinatura. PDFs antigos são históricos e podem estar quitados. Consulte Mais > Promissórias e recibos para recuperar o arquivo. Arquivos PDF já guardados no banco são preservados. Arquivos avulsos e imagens externas ao banco não acompanham o ZIP.

Consultas de títulos a pagar e receber, vendas, bancos, boletos, cálculos de cheques, fornecedores, plano e centros de custo. Relatórios gerenciais de Diário, Razão, DRE, balancete e pendências. Não há todas as funções da V052 de Windows. Edição ou estorno de movimentos, conciliação OFX, manutenção de títulos e rotinas fiscais completas não foram portadas. Não lance no Android esperando que dados sejam mesclados no computador.

## Verificação

O processo executa projeto/teste.py com dados fictícios, valida o JavaScript, compila o aplicativo, assina e verifica o APK. Para testar o banco localmente use Python 3.11 e execute python -B projeto/teste.py. A compilação utiliza Gradle 8.9, Java 17, SDK 35 e Chaquopy 17.2.0. Para manter compatibilidade, preserve os identificadores de aplicação, a pasta interna bases e o segredo de assinatura.
