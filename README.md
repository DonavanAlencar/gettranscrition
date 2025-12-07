# yt_transcriber_gui

Aplicativo desktop simples para Windows (e compatível com outros sistemas) que baixa legendas oficiais de vídeos do YouTube ou realiza transcrição local via Faster-Whisper quando necessário. A interface gráfica foi construída com PySimpleGUI visando usuários não técnicos.

## Recursos principais

- Busca legendas oficiais via `youtube-transcript-api`.
- Caso não existam legendas, baixa o áudio com `yt-dlp` e transcreve localmente com `faster-whisper`.
- Exporta arquivos `.txt` e `.srt` com timestamps, organizando-os por vídeo.
- Interface gráfica amigável com barra de progresso, logs e botões para salvar/copiar transcrições.
- Suporte a seleção de modelo (`small`, `medium`, `large-v3`) e idioma preferencial, com opção de forçar idioma.
- Cancelamento seguro e logs acessíveis diretamente na tela.

## Requisitos

- **Windows 10/11** (também funciona em Linux/macOS com Python 3.10+).
- `ffmpeg` instalado e disponível no `PATH`.
- Python 3.10 ou superior.

## Instalação no Windows

### Instalação Rápida (Recomendada)

1. Instale o [Python 3.11+](https://www.python.org/downloads/windows/) marcando a opção *Add Python to PATH*.
2. Instale o [ffmpeg](https://www.gyan.dev/ffmpeg/builds/) (release *essentials*). Extraia e adicione a pasta `bin` do ffmpeg à variável de ambiente `PATH`.
3. Abra o **Prompt de Comando** ou **PowerShell** e execute:

   ```cmd
   git clone https://github.com/seu-usuario/yt_transcriber_gui.git
   cd yt_transcriber_gui
   setup.bat
   ```

   O script `setup.bat` faz tudo automaticamente:
   - Cria o ambiente virtual
   - Instala todas as dependências
   - Configura tudo para uso

4. Execute a aplicação:

   ```cmd
   start.bat
   ```

   Ou simplesmente:

   ```cmd
   .venv\Scripts\python.exe main.py
   ```

### Instalação Manual (Alternativa)

Se preferir fazer manualmente ou tiver problemas com o script automático:

1. Crie o ambiente virtual:
   ```cmd
   python -m venv .venv
   ```

2. Ative o ambiente virtual:
   ```cmd
   .venv\Scripts\activate.bat
   ```

3. Instale as dependências:
   ```cmd
   pip install --upgrade pip
   pip install --extra-index-url https://PySimpleGUI.net/install PySimpleGUI
   pip install -r requirements.txt
   ```

4. Execute:
   ```cmd
   python main.py
   ```

### Scripts Disponíveis

- **`setup.bat`** - Configura tudo automaticamente (cria ambiente virtual e instala dependências)
- **`start.bat`** - Executa a aplicação (verifica se está configurado)
- **`run.bat`** - Executa a aplicação diretamente
- **`build_windows.bat`** - Gera o executável (.exe) com PyInstaller
- **`activate.bat`** - Ativa o ambiente virtual manualmente
- **`install_dependencies.bat`** - Instala apenas as dependências (requer ambiente virtual)

### Solução de problemas: Política de execução do PowerShell

Se você receber o erro `PSSecurityException` ao tentar ativar o ambiente virtual no PowerShell:

- **Solução rápida:** Use o **Prompt de Comando** (cmd) em vez do PowerShell
- **Solução permanente:** Execute como Administrador no PowerShell:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```
- **Solução temporária:** Execute apenas na sessão atual:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
  ```

### Observações sobre dependências

- `faster-whisper` requer bibliotecas do `ctranslate2`. Em máquinas sem GPU, o aplicativo usa fallback para CPU automaticamente.
- Caso surjam erros relacionados ao Torch ou drivers, experimente modelos menores (`small`) ou edite `transcribe.py` para usar `compute_type="int8"`.

## Como usar

1. Abra o aplicativo (`python main.py`).
2. Informe a URL/ID do vídeo.
3. Ajuste as preferências de idioma (ex.: `pt,pt-BR,en`).
4. Escolha o modelo do Whisper (quanto maior, mais qualidade, porém mais lento).
5. Marque "Forçar idioma" se desejar travar o reconhecimento em um código específico (ex.: `pt`).
6. Defina a pasta de saída.
7. Clique em **Iniciar**. O log exibirá cada etapa: busca por legendas oficiais, download de áudio (quando necessário), transcrição e salvamento.
8. Após o término, utilize os botões **Salvar TXT**, **Salvar SRT**, **Copiar** ou **Abrir pasta de saída**.

> Exemplo de vídeo para testes: <https://www.youtube.com/watch?v=dQw4w9WgXcQ>. Utilize apenas conteúdo com permissão.

## Estrutura de saída

Cada vídeo gera uma subpasta dentro da pasta escolhida, com nome sanitizado. Exemplos de arquivos:

- `VIDEOID/VIDEOID.official.txt`
- `VIDEOID/VIDEOID.official.srt`
- `VIDEOID/VIDEOID.whisper.txt`
- `VIDEOID/VIDEOID.whisper.srt`

## Cancelamento e logs

- O botão **Cancelar** interrompe o download/transcrição atual e limpa recursos temporários.
- Logs detalhados são exibidos em tempo real na interface.

## Empacotando para Windows (PyInstaller)

O repositório fornece o script `build_windows.bat` que automaticamente:
- Ativa o ambiente virtual
- Instala o PyInstaller se necessário
- Gera o executável

Passos para criar o executável:

1. Certifique-se de que o ambiente virtual está criado e as dependências instaladas (veja seção de instalação).
2. Edite `icons/app_icon.ico` se desejar personalizar (opcional). Caso não exista, remova `--add-data` do script ou crie a pasta `icons` com o ícone desejado.
3. Execute `build_windows.bat` (funciona no Prompt de Comando e PowerShell). O executável ficará em `dist/yt_transcriber_gui.exe`.
4. Se utilizar GPU, instale as dependências CUDA correspondentes antes de rodar o executável.

**Nota:** O script `build_windows.bat` instala automaticamente o PyInstaller se ele não estiver presente no ambiente virtual.

### Dicas PyInstaller

- Alguns antivírus podem sinalizar executáveis gerados localmente. Adicione exceção se necessário.
- Para reduzir o tamanho, utilize `--exclude-module` para bibliotecas não utilizadas.
- Caso o modelo não seja encontrado em ambiente offline, coloque-o em `%APPDATA%\faster-whisper` ou ajuste `transcribe.py` para carregar de diretório local.

## Testes

Execute os testes unitários com:

```bash
pytest
```

Os testes cobrem sanitização de nomes, formatação de timestamps e escrita de arquivos `.srt`.

## Extensão futura: fila de vídeos

A arquitetura separa responsabilidades (UI, utilitários de YouTube, transcrição). Para suportar múltiplos vídeos em fila:

- Crie uma estrutura de dados (ex.: `queue.Queue`) para armazenar IDs.
- Adicione botões "Adicionar à fila" e "Processar fila" na interface.
- Faça o worker processar itens até a fila esvaziar.

Documente a funcionalidade adicionando instruções no README se implementar.

## Aviso legal

Respeite os termos de uso do YouTube. Transcreva apenas conteúdos próprios ou com autorização explícita.
