# Arquitetura de Kernels e Suporte EAC Linux v2 — Nox Archinstall

## 1. Kernel Único por Padrão (`linux-cachyos`)

No perfil **Nox Padrão — Recomendado**, o instalador instala **exclusivamente**:
- `linux-cachyos`
- `linux-cachyos-headers`

O kernel bootstrap da ISO (`linux-zen`) é removido durante `scripts/20-cachyos-kernel.sh` para manter o sistema enxuto, com boot direto pela entrada `Arch Linux -> Project Nox` no **Limine** + assinatura UEFI **`sbctl`** + verificação **BLAKE2B**.

---

## 2. Seleção Opcional e Adição Futura de Múltiplos Kernels

Se você desejar instalar kernels adicionais compatíveis com o Limine durante a instalação (menu **Kernel & Bootloader** do assistente TUI) ou meses depois no sistema já instalado:

```bash
sudo pacman -S linux-lts linux-lts-headers
```
*(Ou `linux-cachyos-lts`, `linux-zen`, etc.)*

### Como o Nox lida automaticamente com múltiplos kernels
1. **`limine-mkinitcpio-hook` + `95-nox-sbctl-fallback` + `85-nox-limine-naming-post`:**
   - Gera o `initramfs` com hook `sd-btrfs-overlayfs` / `btrfs-overlayfs`.
   - Mantém o kernel padrão (`/etc/nox-archinstall/default-kernel`, padrão `linux-cachyos`) mapeado em **`//Project Nox`** (`default_entry: Arch Linux/Project Nox`).
   - Preserva os demais kernels compatíveis no menu do Limine identificados pelos seus próprios nomes (`//linux-lts`, `//linux-cachyos-lts`, `//linux-zen`), todos com hash BLAKE2B inscrito e assinados automaticamente pelo `sbctl` (exceto `linux-cachyos-eac`, tratado separadamente abaixo).
   - Remove entradas de kernels desinstalados quando `pacman -Rns <kernel>` é executado.
2. **Utilitário CLI `nox-kernel-ctl` (sem daemon extra):**
   - `nox-kernel-ctl status` — mostra kernel em execução, kernels instalados, entradas do Limine e status EAC.
   - `sudo nox-kernel-ctl set-default <kernel>` — altera qual kernel padrão responde por `//Project Nox`.
   - `sudo nox-kernel-ctl sync` — força `limine-update` + `nox-limine-integrity --force`.
3. **Snapshots Snapper:** cada instalação ou remoção de kernel cria automaticamente um par `PRE` + `POST` no Snapper e sincroniza entradas recuperáveis em `//Snapshots` no Limine.

---

## 3. Caso Especial: `linux-cachyos-eac` e EAC Linux v2

O Easy Anti-Cheat Linux v2 impõe validação criptográfica estrita da cadeia de inicialização. Conforme a documentação oficial do CachyOS e o utilitário `/usr/bin/eac-setup` (`cachyos-settings`):

- **Por que o EAC não usa entrada comum do Limine?**
  - O EAC Linux v2 exige `lockdown=integrity`, `module.sig_enforce=1`, `sysctl.kernel.kexec_load_disabled=1`, LSM `bpf`, **IOMMU ativo**, **TPM 2.0** (measured boot) e **Secure Boot** com **CA do CachyOS EAC** (`cachyos-eac-signing-key`) em `systemd-boot` assinado pela CachyOS (`systemd-boot-cachyos-signed`).
  - O **Limine**, chaves locais `sbctl` autoassinadas e entradas comuns no `limine.conf` **não** atendem às medições TPM e assinaturas exigidas pelo EAC Linux v2.
- **Como o Nox preserva segurança sem prometer o que o Limine não faz:**
  - `linux-cachyos-eac` **não** é instalado por padrão nem durante a fase offline da ISO.
  - Se o usuário instalar `linux-cachyos-eac` futuramente, `nox-limine-normalize` omite a entrada convencional no Limine (exibindo comentário orientativo) e `95-nox-sbctl-fallback` / `nox-secureboot-verify` nunca sobrescrevem a assinatura CachyOS EAC CA desse kernel com chaves locais `sbctl`.
  - Para configurar corretamente quando desejar:
    1. Garanta **Secure Boot ativo**, **TPM 2.0** e **IOMMU** habilitados na UEFI.
    2. Execute a ferramenta oficial da CachyOS: `sudo eac-setup` (instala `linux-cachyos-eac`, `systemd-boot-cachyos-signed`, inscreve o CA EAC preservando chaves locais/Microsoft e cria entrada UEFI dedicada `CachyOS EAC`).
    3. Valide os requisitos com `sudo eac-status`.
    4. Quando precisar iniciar no ambiente EAC sem trocar o bootloader padrão diário (Limine), use `sudo nox-kernel-ctl eac-boot` (equivalente a `sudo eac-setup boot` via UEFI `BootNext` único).
- **Nota de honestidade técnica:** mesmo com `linux-cachyos-eac`, `systemd-boot-cachyos-signed`, Secure Boot, TPM 2.0 e IOMMU configurados, a compatibilidade com títulos específicos (como Fortnite ou jogos com políticas externas por publicadora) depende do suporte ativo dos servidores do jogo no Linux e não pode ser garantida pelo instalador.
