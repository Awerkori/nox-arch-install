# Nota Histórica — Descontinuação do Topgrade e Atualizações com Pacman/Paru + ProtonPlus

> **Aviso de ciclo de vida (v1.1.0+):** o `topgrade-bin`, o wrapper `/usr/local/bin/topgrade` e as configurações em `topgrade.d` foram **completamente removidos** da instalação padrão do Nox Archinstall a partir da versão `v1.1.0`. Este arquivo é mantido apenas como referência histórica de links da release `v1.0.0-rc10`.

## Como atualizar o sistema a partir da v1.1.0 (`v1.2.1+` com Pollen Desktop)

1. **Repositórios oficiais:** `sudo pacman -Syu`
2. **Repositórios oficiais + AUR (com consolidação automática de snapshots PRE+POST):** `paru -Syu`
3. **Atualização e rollback do Pollen Desktop (`pollen-git`):** `nox-pollen-ctl update` / `nox-pollen-ctl rollback` (commit homologado `v1.2.1`: `bdf3d3a38ce0e934a2dd4437a054a87a18befe7a`; rollback explícito `v1.2.0`: `nox-pollen-ctl rollback 88110a43c013b7ecfbd0af9b19cd27378c9fb0e4`)
4. **Versões Proton (`GE-Proton`, `DWProton` e `Proton-CachyOS SLR`):** gerenciadas diretamente pelo aplicativo **ProtonPlus** (`protonplus`) e pelo pacote `proton-cachyos-slr`.

## Preservação do Snapper e Limine

- Hooks do `snap-pac` (`05-snap-pac-pre.hook` e `zz-snap-pac-post.hook`) e o cleanup imediato (`zzz-99-nox-snapper-cleanup.hook` -> `/usr/local/libexec/nox/nox-snapper-cleanup`) continuam ativos integralmente.
- Execuções de `paru -Syu` com múltiplas transações (repositórios oficiais + AUR) consolidam os snapshots no `anchor_pre` inicial, preservando um único par `PRE + POST` válido no Limine.
