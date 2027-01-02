# Verificações Pós-Instalação em Hardware Físico (`HARDWARE_PHYSICAL_REQUIRED`)

Os itens abaixo dependem de periféricos, firmware ou GPU físicos e **não** podem ser homologados integralmente em VM virtualizada (`virtio-gpu` / `llvmpipe` / rede NAT):

1. **GPU AMD Radeon RX 9060 XT (`amdgpu`), Mesa/RADV/Vulkan e Captura Nativa do Pollen:**
   ```bash
   lspci -nnk | grep -A3 -E 'VGA|Display|3D'
   vulkaninfo --summary 2>/dev/null || glxinfo -B 2>/dev/null
   journalctl -k -b --no-pager | grep -Ei 'amdgpu|drm.*error'
   # Validar screenshot nativo com aceleracao EGL de hardware (na VM llvmpipe exige WLR_RENDERER_ALLOW_SOFTWARE):
   pollen-msg screenshot-all
   ```

2. **Monitores Samsung Odyssey G5 (`DP-1`, `2560x1440@165Hz`) e AOC (`HDMI-A-1`, `1920x1080@100Hz` vertical), VRR e HDR:**
   ```bash
   umbriel outputs
   umbriel workspaces
   # Conferir taxas reais (165 Hz / 100 Hz), alinhamento sem sobreposicao e XWayland primary:
   xrandr --query | grep -E ' connected( primary)? '
   ```
   Confirmar também ativação e estabilidade de VRR/HDR no monitor Samsung caso habilitado em `Pollen Settings` (`Mod+Shift+C`).

3. **Pollen Desktop, Plugins e Integridade da Sessão:**
   ```bash
   nox-pollen-ctl status
   pollen-desktop config validate
   umbriel config validate -c ~/.config/umbriel/config.toml
   systemctl --failed
   systemctl --user --failed
   ```

4. **Teclado AULA F75 (`us`/`intl` com dead keys):**
   - Testar no Kitty e no Luciole: `' + e -> é`, `' + c -> ç`, `~ + a -> ã`, `^ + e -> ê`, `" + space -> "`.
   - Diagnosticar duplicação apenas se ocorrer: `sudo libinput debug-events`.

5. **Headset HAVIT Fuxi H3 (`FuxiH3`, `040b:0897`):**
   ```bash
   lsusb -nn | grep -i 040b:0897
   cat /etc/udev/rules.d/99-fuxi-h3-power.rules
   cat ~/.config/wireplumber/wireplumber.conf.d/99-fuxi-h3-mic.conf
   pactl list cards | grep -A15 -i fuxi
   amixer -c FuxiH3 contents | grep -A2 "PCM Playback Volume"
   paplay /usr/share/sounds/alsa/Front_Left.wav
   paplay /usr/share/sounds/alsa/Front_Right.wav
   ```

   **Controle 8BitDo Ultimate 2 Wireless (`2dc8:6012` DInput / `2dc8:310b` XInput / `2dc8:6013` receptor ocioso):**
   - Para utilizar os botões extras (`PL`, `PR`, `L4`, `R4`) e o giroscópio no Steam Input (com firmware compatível), desligue o controle fora da base e ligue segurando **`B + Home`** (modo DInput `2dc8:6012`).
   - Valide `/etc/udev/rules.d/71-8bitdo-u2w.rules` (`MODE="0660", TAG+="uaccess"`) e permissões de `/dev/hidraw*` ao conectar.

6. **Microfone analógico P2 e infraestrutura de áudio (sem HushMic):**
   ```bash
   wpctl status
   pactl list sources short
   pactl get-default-source
   ```
   Confirmar que a fonte padrão pertence ao dispositivo físico de entrada (e NÃO a `Monitor of`, `HDMI` ou dispositivo virtual inexistente).

7. **Caixa de som Bluetooth:**
   ```bash
   systemctl status bluetooth --no-pager
   bluetoothctl
   # parear/conectar dispositivo e validar sink A2DP:
   pactl list sinks short
   ```

8. **Wi-Fi / Bluetooth Intel AX210 (`iwlwifi` + `iwd` + regdomain BR):**
   ```bash
   nmtui   # ou nmcli device wifi connect "<SSID>" password "<SENHA>"
   iw reg get
   systemctl --failed
   ethtool -k wlan0 | grep -E 'tcp-segmentation-offload|generic-segmentation-offload|generic-receive-offload'
   ```
   (Para desativar power save em uma conexão específica: `nmcli connection modify "<CONEXAO>" 802-11-wireless.powersave 2`.)

9. **Ajuste fino de alinhamento vertical do monitor AOC (opcional):**
   - Posição padrão configurada: `[2560, -350]` em `~/.config/umbriel/outputs.toml`.
   - Para ajustar sem perder no próximo login, edite `~/.config/umbriel/outputs.local.toml`:
     ```toml
     [output."HDMI-A-1"]
     position = [2560, -350]
     ```
     e aplique com `umbriel msg config-reload`.

10. **Ativação final do Secure Boot na BIOS MSI PRO B650M-P (`MS-7E27`, `FQ0001`):**
    Durante a instalação, `sbctl`, chaves privadas únicas (`/var/lib/sbctl/keys/`), assinatura do Limine (`limine_x64.efi` e `BOOTX64.EFI`) e enrollment criptográfico do `limine.conf` (`ENABLE_ENROLL_LIMINE_CONFIG=yes`) já foram automatizados. Para ativar o enforcement na UEFI:
    1. Reinicie para o setup UEFI/BIOS (`systemctl reboot --firmware-setup`).
    2. Em **Security / Boot -> Secure Boot**, coloque em **Custom / Setup Mode** (limpando/deletando chaves PK/KEK/db existentes) e **salve**.
    3. Inicie o Arch Linux normalmente e execute (requer confirmação explícita; inclui certificados Microsoft por padrão para preservar Option ROM da GPU Radeon):
       ```bash
       sudo nox-secureboot-enroll
       ```
    4. Reinicie na BIOS, ative **Secure Boot = Enabled** (seguindo [`SECURE-BOOT-MSI.md`](SECURE-BOOT-MSI.md) para `FQ0001`) e confirme após o boot:
       ```bash
       sudo sbctl status
       sudo nox-secureboot-verify --require-active
       sudo /usr/local/libexec/nox/nox-limine-integrity --verify
       ```

11. **Atualizações (`pacman` / `paru` / `nox-pollen-ctl`), ProtonPlus e Desempenho Real de Jogos:**
    - `Proton-CachyOS SLR` já vem pré-instalado em `/usr/share/steam/compatibilitytools.d/proton-cachyos-slr/`.
    - Após instalar Steam/Heroic/Lutris/Bottles, abra o **ProtonPlus** pelo launcher do Pollen para baixar `GE-Proton`/`DWProton`, e valide desempenho real de jogos (Vulkan/RADV, `scx_lavd`, GameMode, áudio Fuxi H3, controle 8BitDo e frame pacing).
    - Use `sudo pacman -Syu` / `paru -Syu` para atualizar o sistema (com snapshots automáticos `PRE`/`POST` no Limine) e `nox-pollen-ctl update` / `nox-pollen-ctl rollback` para acompanhar ou reverter revisões do `pollen-git`.

12. **Discord Game Presence após instalar Discord e executar um jogo:**
    - Confirme `systemctl --user is-active discord-game-presence.service` e valide com `discord-game-presence --scan` durante um jogo real.

13. **Múltiplos Kernels Futuros e Kernel CachyOS EAC (TPM 2.0 físico):**
    - No perfil padrão, confirme apenas `linux-cachyos` via `nox-kernel-ctl status`.
    - Se instalar `linux-cachyos-eac` futuramente, configure Secure Boot + TPM 2.0 + IOMMU conforme [`KERNELS-AND-EAC.md`](KERNELS-AND-EAC.md).

14. **Quantum de baixa latência PipeWire em hardware físico:**
    - Em VMs, o arquivo upstream `/usr/share/pipewire/pipewire.conf` impõe `default.clock.min-quantum = 1024` para evitar estalos de áudio virtualizado.
    - No hardware físico, confirme que `/etc/pipewire/pipewire.conf.d/10-nox-low-latency.conf` (`quantum = 256`, `min-quantum = 64`) e `10-nox-pulse.conf` entram em vigor normalmente:
      ```bash
      pw-metadata -n settings
      pw-top -b -n 2 | head -n 20
      ```

15. **Decodificação por hardware do wallpaper animado (`mpvpaper` / VA-API) e notificações de apps reais:**
    - Em VM (`virtio-vga`), `mpvpaper` roda em decodificação por software; na Radeon RX 9060 XT, valide decodificação VA-API (`vainfo`), baixo uso de CPU/GPU e pausa automática em jogos em tela cheia e ao bloquear a tela.
    - Valide notificações reais do Discord, Telegram e WhatsApp em conjunto com o silenciamento seletivo de capturas/MPRIS/wallpaper em `~/.config/pollen/nox-notifications.toml`.

16. **Otimizações adaptativas de rede, NVMe, HID e GameMode:**
    - Confirme `sysctl net.ipv4.tcp_congestion_control net.ipv4.tcp_slow_start_after_idle vm.dirty_bytes vm.watermark_scale_factor`.
    - Valide ausência de EEE (`Energy Efficient Ethernet`) na Realtek RTL8125 (`ethtool --show-eee enp*`), `nvme_core.default_ps_max_latency_us=5500` em `/proc/cmdline` e ausência de autosuspend indevido em receptores USB HID (`AULA F75`, mouse, `8BitDo`, `Fuxi H3`).
