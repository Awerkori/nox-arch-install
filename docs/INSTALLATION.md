# Guia de Instalação Passo a Passo — Nox Archinstall (`v1.2.1`)

Este guia explica, do começo ao fim e sem exigir experiência avançada com o `archinstall`, como instalar o **Nox Archinstall (Project Nox)** com **Pollen Desktop** a partir da mídia oficial do Arch Linux mantendo verificação criptográfica de integridade em todos os estágios.

O fluxo completo resume-se a:

> **ISO oficial do Arch Linux → Conexão com a Internet → Comando Oficial `v1.2.1` → Assistente TUI Obsidian Purple (`Disco` → `Conta` → `Hostname` → `Idioma/Teclado/Fuso` → `Opções Adicionais` → `Resumo e Confirmação Destrutiva`) → Progresso em Tempo Real (`1/13`–`13/13`) → Reinicialização.**

---

## 1. Antes da instalação (Pré-requisitos e Preparação)

### 1.1. Faça backup dos seus arquivos pessoais
A instalação do Project Nox **formatará integralmente o SSD escolhido**, recriando a tabela de partições GPT (`/boot` de 4 GiB em FAT32 + partição raiz em Btrfs). Copie qualquer documento, chave, foto ou projeto importante para um disco externo ou nuvem antes de iniciar.

### 1.2. Requisitos mínimos do computador
- **Processador (CPU):** compatível com **`x86-64-v4`** (AMD Ryzen séries 7000/9000 — Zen 4 / Zen 5). O instalador verifica esse requisito automaticamente na etapa `00-preflight` porque utiliza os repositórios otimizados `cachyos-znver4`.
- **Modo de inicialização da placa-mãe:** **UEFI 64 bits** (modo CSM / Legacy BIOS desativado).
- **Espaço livre no SSD de destino:** mínimo técnico de **20 GiB** (recomendado **64 GiB ou mais**; em máquinas físicas com `>= 24 GiB` de RAM e disco amplo, o instalador dimensiona o swapfile Btrfs de 32 GiB automaticamente).
- **Memória RAM:** recomendado **8 GiB+** (em máquinas/VMs com `< 14 GiB` físicos disponíveis — desconsiderando swap ZRAM —, o instalador reduz automaticamente o paralelismo de compilação AUR e aplica `!lto` para evitar thrashing/OOM ao compilar `pollen-git`).
- **Conexão ativa com a internet:** necessária durante toda a instalação para baixar os pacotes oficiais do Arch Linux, CachyOS, AUR e o payload verificado da versão.

### 1.3. ISO oficial homologada e versão do `archinstall`
- O Project Nox **não** possui ISO própria: você deve usar a **ISO oficial do Arch Linux**.
- O instalador foi homologado na ISO oficial **`archlinux-x86_64.iso`** com **`archinstall 4.5`** (`archlinux-2026.11.01-x86_64.iso`).
- Por segurança, o assistente `nox-install.py` verifica automaticamente se está rodando como `root` em modo UEFI dentro da ISO oficial (`/run/archiso`) e se a versão do `archinstall` pertence à série homologada **`4.5`** (`4.5` ou `4.5.*`), bloqueando qualquer execução acidental no sistema hospedeiro.

### 1.4. Por que o Secure Boot deve estar desativado para iniciar a ISO oficial
- **Recomendação obrigatória para a instalação:** antes de dar boot pelo pendrive da ISO do Arch Linux, entre na BIOS/UEFI (tecla `Del` na MSI PRO B650M-P) e confirme que **Secure Boot** está como **`Disabled`**.
- **Não apague nem altere as chaves do firmware antes de instalar o sistema.** As etapas 1, 2 e 3 do Secure Boot (geração das chaves locais `sbctl`, assinatura dos binários EFI/kernel e inscrição do hash BLAKE2B em `/boot/limine.conf`) são preparadas automaticamente durante a instalação. As etapas 4 e 5 (inscrição das chaves na NVRAM e ativação na BIOS) são realizadas depois seguindo [`docs/SECURE-BOOT.md`](SECURE-BOOT.md) ou [`docs/SECURE-BOOT-MSI.md`](SECURE-BOOT-MSI.md).

### 1.5. Como confirmar que a ISO iniciou em modo UEFI
No prompt `root@archiso ~ #`, execute:

```bash
ls /sys/firmware/efi/efivars
```

Se uma lista de variáveis EFI aparecer, a ISO iniciou em modo UEFI.

---

## 2. Conexão à Internet na ISO Oficial

- **Ethernet:** obtém IP automaticamente via DHCP (`systemd-networkd`).
- **Wi-Fi (`iwctl`, ex. Intel AX210):**
  ```bash
  iwctl device list
  iwctl station wlan0 scan
  iwctl station wlan0 get-networks
  iwctl station wlan0 connect "NOME_DA_REDE"
  ```
- **Confirme a conectividade:**
  ```bash
  curl -I https://archlinux.org
  ```
  (Se DNS/HTTPS falhar, confira `timedatectl status`, ative `timedatectl set-ntp true` e confirme o IP com `ip addr show`.)

---

## 3. Cadeia de Confiança e Comando Oficial de Instalação

> **Estado das versões no GitHub:**
> - **Versão atual (`v1.2.1`):** release oficial em [`releases/tag/v1.2.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.2.1), notas em [`RELEASE-NOTES-v1.2.1.md`](RELEASE-NOTES-v1.2.1.md) e manifesto [`manifests/release.json`](../manifests/release.json).
> - **Releases históricas preservadas (`v1.2.0`, `v1.1.0`, `v1.0.2`, `v1.0.1` e `v1.0.0`):** mantidas intactas para referência histórica.

### Comando Curto Oficial (Recomendado) — Versão `v1.2.1`

> **AVISO DESTRUTIVO:** O disco selecionado durante a instalação será **formatado integralmente** e **todos os dados existentes serão apagados permanentemente**.

Na ISO oficial do Arch Linux (`root@archiso`), execute:

```bash
curl --proto '=https' -fsSL https://raw.githubusercontent.com/Awerkori/nox-arch-install/v1.2.1/i | sh
```

O iniciador oficial [`i`](../i) (na tag imutável **`v1.2.1`**) baixa `bootstrap/nox-install.py` do commit congelado `a1acd475f3290c0e8a271f0635ddeffb8d971bd6` via HTTPS estrito, confere o SHA-256 `27b6727b0ae658b1d38c07d6ace52a7605d3e028752462296c943b8c030aa70f`, restaura `umask 022` e inicia a TUI em `/dev/tty`, que em seguida verifica `user_configuration.json` e o payload da `v1.2.1`.

---

### Método Manual Completo com Hashes Explícitos (Referência Avançada — `v1.2.1`)

| Artefato (`v1.2.1`) | Origem Congelada | SHA-256 Verificado |
|---|---|---|
| `i` (iniciador curto) | [`raw/.../1bb31e4b/i`](https://raw.githubusercontent.com/Awerkori/nox-arch-install/1bb31e4b644363aad93555dd68657e687995fcde/i) | `d1396532122a18a4c4f1ed2274fc48bf227b3e416597f8ffa0a2fc5e6fbf04a7` |
| `nox-install.py` | [`releases/download/v1.2.1/nox-install.py`](https://github.com/Awerkori/nox-arch-install/releases/download/v1.2.1/nox-install.py) | `27b6727b0ae658b1d38c07d6ace52a7605d3e028752462296c943b8c030aa70f` |
| `user_configuration.json` | [`releases/download/v1.2.1/user_configuration.json`](https://github.com/Awerkori/nox-arch-install/releases/download/v1.2.1/user_configuration.json) | `df0ee6e845e05de8e5f97413d07f1c36311c3a0005efe6dc4754f8d1c010a758` |
| `nox-archinstall-payload-v1.2.1.tar.gz` | [`releases/download/v1.2.1/nox-archinstall-payload-v1.2.1.tar.gz`](https://github.com/Awerkori/nox-arch-install/releases/download/v1.2.1/nox-archinstall-payload-v1.2.1.tar.gz) | `cf5c38ba22e87cabb66e19c2ff1b4af4615b10935c29370be1c6f122f6fcacd3` |
| `nox-archinstall-payload-v1.2.1.tar.gz.sha256` | [`releases/download/v1.2.1/nox-archinstall-payload-v1.2.1.tar.gz.sha256`](https://github.com/Awerkori/nox-arch-install/releases/download/v1.2.1/nox-archinstall-payload-v1.2.1.tar.gz.sha256) | `0524e13fe6c9bdfeb63ae687fa568743b23db79f9b19b642365fea162049222e` |

```bash
sh -c 'set -eu; d=$(umask 077; mktemp -d); trap "rm -rf \"$d\"" EXIT INT TERM; \
curl --proto "=https" --proto-redir "=https" --tlsv1.2 -fsSL https://github.com/Awerkori/nox-arch-install/releases/download/v1.2.1/nox-install.py -o "$d/nox-install.py"; \
printf "%s  %s/nox-install.py\n" "27b6727b0ae658b1d38c07d6ace52a7605d3e028752462296c943b8c030aa70f" "$d" | sha256sum -c -; \
curl --proto "=https" --proto-redir "=https" --tlsv1.2 -fsSL https://github.com/Awerkori/nox-arch-install/releases/download/v1.2.1/user_configuration.json -o "$d/nox-cfg.json"; \
printf "%s  %s/nox-cfg.json\n" "df0ee6e845e05de8e5f97413d07f1c36311c3a0005efe6dc4754f8d1c010a758" "$d" | sha256sum -c -; \
umask 022; python3 "$d/nox-install.py" --config "$d/nox-cfg.json"'
```

> **Nota sobre `umask` e modelo de confiança:** O download é feito com `umask 077` (`0600`), os arquivos passam por `sha256sum -c -` antes de executar código Python, e `umask 022` é garantido antes do `archinstall`. Sem chave pública offline pré-instalada na ISO do Arch Linux, a autenticidade apoia-se em HTTPS/TLSv1.2+ sem downgrade e pinagem criptográfica SHA-256 explícita.

### Cadeia Acíclica `v1.2.1` e Releases Anteriores Preservadas (`v1.2.0`, `v1.1.0`, `v1.0.2`, `v1.0.1` e `v1.0.0`)

A cadeia congelada completa da **`v1.2.1`** em [`manifests/release.json`](../manifests/release.json) utiliza (`i` `1bb31e4b644363aad93555dd68657e687995fcde` → `bootstrap/nox-install.py` `a1acd475f3290c0e8a271f0635ddeffb8d971bd6` → `user_configuration.json` `6af344c95ee1b5a31fda07dacc9deb5d730b1555` → `nox-archinstall-payload-v1.2.1.tar.gz`) com isolamento interno de `umask 022`:
- `i`: `d1396532122a18a4c4f1ed2274fc48bf227b3e416597f8ffa0a2fc5e6fbf04a7`
- `nox-install.py`: `27b6727b0ae658b1d38c07d6ace52a7605d3e028752462296c943b8c030aa70f`
- `user_configuration.json`: `df0ee6e845e05de8e5f97413d07f1c36311c3a0005efe6dc4754f8d1c010a758`
- `nox-archinstall-payload-v1.2.1.tar.gz`: `cf5c38ba22e87cabb66e19c2ff1b4af4615b10935c29370be1c6f122f6fcacd3` (`.sha256`: `0524e13fe6c9bdfeb63ae687fa568743b23db79f9b19b642365fea162049222e`)

Para conferência histórica, os digests originais das releases anteriores permanecem intactos:
- **`v1.2.0`** ([`releases/tag/v1.2.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.2.0)): `i` `4d880e7965960e83042e5c82877bc4a89cab4f84e6672680f922c8e1686dd340` (commit `0e22c8eae17efb163ef2763a85b61a0732aac8c5`), `nox-install.py` `994bc1a2186aec429a1c51789709cc01e106f7b361b57be8552e1cdb3c8da714` (commit `73fa025b96ee0f6081a9121d3e177d7bf984c902`), `user_configuration.json` `f0ba095bc995aedc04286a9bad64c48ca495bd0b7dbc90a48f66ddfc2c735f01` (commit `f24461166cc0580c388b6390fdf9ccf228f7f1ab`), `nox-archinstall-payload-v1.2.0.tar.gz` `c74ed62a4182346ae8769e6e4ebbf74d16dd8929a0fd57fd937b7dc4b4e2f9b2` (`.sha256` `58b3ff3199cd5c79f521090e568f23acc822d55677645faed6881a25b57a19e0`)
- **`v1.1.0`** ([`releases/tag/v1.1.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.1.0)): `i` `bb0103f18d83f9c0b7b94c8a4d479e2cdb40a1600f8e2a316ac8d94ab691560e` (commit `eed4d6b7a7ed15b9d1c277f8ed480f9b5d84546e`), `nox-install.py` `eabf47192b44e68a21fa2d91895999f6b788ddae3cf8b4e80bb74d820d86b5d9` (commit `eb51c51ea8ed1cc1b05faa4fdd9a843c4754ff3d`), `user_configuration.json` `acf42fdf968d17d50d2f35026aee80e3ae897edc850c567dfa9d684391114921` (commit `ee5dd2a4cfe9d3cab717f797fd881f8c340d9e7b`), `nox-archinstall-payload-v1.1.0.tar.gz` `d7169aba595a483848193598dc35d7409e78c62ace35327e77caab3f3065951c` (`.sha256` `41ce9d306293775ba0f73ba7872c54d67808f8c68dbf2c4a6dc3bbe44f91d8d7`)
- **`v1.0.2`** ([`releases/tag/v1.0.2`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.2)): `i` `a517cb46a9a1079a1370234dd1be6c9b37a87782be055364932ed58571e7ba05` (commit `761725f7279fc11b086f76ab806bef204aec5eba`), `nox-install.py` `6d0bf5a220badb5c67d057d7ae81947ff90fca6011c4de4b7a2f442bf8042ddf` (commit `f9f6c46ba7461d5b6166d34706a5bd868ad628c6`), `user_configuration.json` `c7c27cbb719d2dce415c68b2c1926fcafd4656045cfe966ebb3331fb2ffe8775` (commit `e50bab32d642dee85ede329100ba451d2f82f491`), `nox-archinstall-payload-v1.0.2.tar.gz` `723c46bb9d6ae2965988e99d25b3198340feb24bdf7a71b5f4b0c1179fe5a774` (`.sha256` `249dd2367c6b7bec1f7145b798a8577f8988f0c2c02ef8603c61f27d71969d1f`)
- **`v1.0.1`** ([`releases/tag/v1.0.1`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.1)): `nox-install.py` `fa6c2a3b1ee86cd60976857555326bf6a63c341914e9c061f557a62a74e03b47`, `user_configuration.json` `9cb32121cb9a87b54b7c07749a92d3b8cb6cffcf6e4dadc502f3fa9a3da3a867`, `nox-archinstall-payload-v1.0.1.tar.gz` `52008f9c454c8b39c91d6e51b3546f6a76546f021c3c6a0850dc7a55d5bf92b2`
- **`v1.0.0`** ([`releases/tag/v1.0.0`](https://github.com/Awerkori/nox-arch-install/releases/tag/v1.0.0)): `nox-install.py` `fce3f9a83e2b8c13666cf583f143096de37b8dd312e59dd8c6af4acbabb82f10`, `user_configuration.json` `6754aefcdfb659e1abdfb5036c158a609d1672f945186a1e692edeab2e104e4c`, `nox-archinstall-payload-v1.0.0.tar.gz` `08fbf62a2325b2a3a4b30a3d7ec4b986bc17f412970ba25f83839624444d6fd9`

---

## 4. Assistente TUI Obsidian Purple, Personalizações e Retomada Segura

> **AVISO CRÍTICO:** O disco selecionado na etapa de armazenamento terá **todas as suas partições e dados apagados permanentemente**.

Na `v1.2.1`, o assistente TUI em `curses` (com fallback texto `--no-tui` / `NO_COLOR`) traz alto contraste em VT de 8/16 cores e 256 cores, limpeza de tela ao entrar no progresso, sanitizador monotônico que remove barras cruas do `pacman`/`archinstall 4.5`, barra de etapas em linha única, destaque full-width e aviso destrutivo vermelho no resumo final. O perfil padrão (**`linux-cachyos` único + Limine + Snapper + Pollen Desktop**) vem pré-configurado:
1. **Disco de Destino:** lista SSDs elegíveis (`>= 20 GiB`) e exige digitar o nome curto (`nvme0n1`/`vda`).
2. **Conta de Usuário & Senha:** usuário padrão com `sudo` automático (`wheel`, `root` bloqueado), senha oculta em `tmpfs` (`0700`/`0600`).
3. **Nome do Computador (Hostname):** editável (sugestão `Nox-Device-PC`).
4. **Idioma, Teclado e Fuso Horário:** padrões `en_CA.UTF-8`, `us-acentos`, `America/Sao_Paulo`.
5. **Opções Adicionais:** apps opcionais categorizados (0 por padrão), compressão Btrfs (`zstd`/`zstd:1`/`zstd:6`) + `@swap`, perfil CPU/periféricos e diagnóstico de rede (guia multi-kernel/EAC em [`KERNELS-AND-EAC.md`](KERNELS-AND-EAC.md), bootloaders em [`BOOTLOADER-ROADMAP.md`](BOOTLOADER-ROADMAP.md)).
6. **Resumo Final, Progresso Real & Retomada (`--resume-chroot`):** acompanha as 13 etapas (`00-preflight`–`90-first-boot`) via `/var/lib/nox-archinstall/progress.jsonl`, grava logs em `/var/log/nox-archinstall/stages/` e permite retomada sem reformatar.

---

## 5. Depois da instalação (Primeiro Boot e Primeiro Login no Pollen Desktop)

Ao concluir e voltar ao prompt da ISO, remova o pendrive e reinicie (`reboot`):

1. **Menu de Boot Limine:** tema escuro **Project Nox** com entrada padrão **`Arch Linux → Project Nox`** (`linux-cachyos`, timeout `5s`).
2. **Tela de Login (`Pollen Login` / `Pollen Greeter`):**
   - Tela em **2 passos**: no primeiro card (com o emblema roxo/dourado do Nox, seu usuário e a sessão **`Pollen`** selecionados), clique em **`Continue`** (ou pressione `Enter`); em seguida, digite sua senha e pressione `Enter` para entrar.
3. **Primeiro Login no Desktop (`Pollen Desktop` — Umbriel + Luciole):**
   - Compositor **Umbriel** (`dwindle`), barra superior e dock transparentes do **Pollen Desktop** e wallpaper animado via `mpvpaper` carregam automaticamente.
   - Em dual monitor físico (Samsung `DP-1` + AOC vertical `HDMI-A-1`), o `nox-display-profile` aplica `2560x1440@165Hz` e `1920x1080@100Hz` rotacionado a 90° automaticamente.
4. **Atalhos principais:**
   - `Super` ou `Super + R`: **Launcher minimalista** do Pollen (base limpa: `Firefox`, `kitty`, `Luciole`, `ProtonPlus`; jogos Steam, apps Android Waydroid, ferramentas OpenJDK/Qt, Obsidian e ZAP permanecem pesquisáveis diretamente na busca normal sem prefixos).
   - `Super + Q`: terminal **Kitty** (`nox-fastfetch`).
   - `Super + E` ou `Ctrl + E`: gerenciador de arquivos **Luciole**.
   - `Super + Shift + C`: **Pollen Settings**.
   - `Super + C`: fechar janela focada.
   - `Super + L`: bloquear sessão (**Pollen Lock Screen**).
   - Tabela completa em [`docs/KEYBINDS_MIGRATION.md`](KEYBINDS_MIGRATION.md).
5. **Verificação rápida e manutenção do Pollen Desktop:**
   ```bash
   cat /var/lib/nox-archinstall/status.json
   nox-pollen-ctl status
   sudo nox-secureboot-verify
   systemctl --failed
   systemctl --user --failed
   ```
   Para acompanhar o desenvolvimento futuro do Pollen sem reinstalar o sistema:
   ```bash
   nox-pollen-ctl update     # Atualiza pollen-git via paru (com snapshot Snapper PRE/POST)
   nox-pollen-ctl rollback   # Recompila o commit homologado da v1.2.1 (bdf3d3a38ce0e934a2dd4437a054a87a18befe7a)
   # Rollback histórico opcional para v1.2.0:
   # nox-pollen-ctl rollback 88110a43c013b7ecfbd0af9b19cd27378c9fb0e4
   ```
   Para validações de hardware físico e Secure Boot na BIOS MSI, consulte [`docs/POST_INSTALL_CHECKS.md`](POST_INSTALL_CHECKS.md) e [`docs/SECURE-BOOT-MSI.md`](SECURE-BOOT-MSI.md).
