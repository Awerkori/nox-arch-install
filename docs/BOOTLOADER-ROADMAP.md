# Roadmap de Bootloaders — Limine, GRUB e systemd-boot (Project Nox)

## 1. Status Atual (v1.1.0)

| Bootloader | Status no Instalador | Suporte Snapper Btrfs | Secure Boot (`sbctl`) | Integridade Criptográfica |
| :--- | :--- | :--- | :--- | :--- |
| **Limine** | **Padrão e Recomendado (Único Selecionável)** | Nativo via `limine-snapper-sync` + `btrfs-overlayfs` + menu `//Snapshots` | Completo via `sbctl` + hooks `limine-enroll-config` e `95-nox-sbctl-fallback` | Verificação BLAKE2b (`b2sum` de `/boot/limine.conf` embutido em `limine_x64.efi`) via `nox-limine-integrity` |
| **GRUB** | **Indisponível (Planejado para etapa futura)** | Requer `grub-btrfs` + `grub-btrfsd` + regeneração `grub-mkconfig` | Exige assinatura manual de `grubx64.efi` com módulos embutidos ou shim | Não possui enrollment nativo equivalente de `grub.cfg` dentro do binário EFI |
| **systemd-boot** | **Indisponível (Planejado para etapa futura)** | **Incompatível nativamente** com rollback interativo de snapshots Btrfs no menu de boot sem tooling customizado | Suporta `sbctl` em kernels/UKIs, mas requer UKI ou entradas `loader/entries/*.conf` separadas | Não possui cadeia equivalente `limine-snapper-sync` + `limine-enroll-config` |

---

## 2. Análise Técnica de Viabilidade

### Por que o Limine permanece como único caminho selecionável nesta versão

O caminho homologado do Nox (`scripts/20-cachyos-kernel.sh`, `scripts/60-snapshots.sh`, `configs/bin/nox-limine-normalize`, `configs/bin/nox-limine-integrity`, `configs/bin/nox-limine-snapper-restore` e `configs/boot-hooks/*`) acopla quatro requisitos interdependentes:

1. **Rollback direto pelo menu de boot:** inicialização direta no snapshot `PRE` (`Ponto de Segurança`) com overlay gravável (`btrfs-overlayfs`) e promoção durável via `limine-snapper-restore`.
2. **Normalização atômica do menu:** substituição automática de entradas genéricas pelo tema `Project Nox` (`timeout: 5`, `default_entry: Arch Linux/Project Nox`, wallpaper Obsidian Purple).
3. **Verificação criptográfica antes do boot:** `limine-enroll-config` grava o hash BLAKE2b de `/boot/limine.conf` no próprio executável EFI antes de `sbctl sign-all` assinar os binários para o Secure Boot.
4. **Proteção contra desligamento abrupto durante transações:** `nox-limine-integrity-shutdown.service` + `/run/nox-limine-tx.dirty` garantem convergência mesmo em queda de energia no meio de uma atualização.

### O que falta para habilitar GRUB ou systemd-boot com o mesmo nível de segurança

1. **GRUB (viabilidade média, alto esforço de validação):**
   - Implementar estágio dedicado alternativo em `20-cachyos-kernel.sh` e `60-snapshots.sh` com `grub` + `grub-btrfs`, gerador de entrada temática Obsidian Purple, política de assinatura `sbctl` compatível com módulos GRUB e suíte completa de testes de rollback durável em VM UEFI + Secure Boot.
2. **systemd-boot (viabilidade baixa para paridade Snapper):**
   - O `systemd-boot` não oferece suporte nativo equivalente ao `limine-snapper-sync` para listar e inicializar snapshots `PRE`/`POST` arbitrários do Snapper sem construir um gerador de UKIs/entradas efêmeras por snapshot e um fluxo próprio de restauração.

Por esses motivos, para não introduzir caminhos não homologados nem comprometer a segurança de boot e recuperação, **apenas o Limine está habilitado para seleção** na `v1.1.0`, exibindo GRUB e systemd-boot como indisponíveis nesta etapa.
