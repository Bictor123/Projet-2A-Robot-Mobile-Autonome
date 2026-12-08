arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -O2 -nostdlib -T 
linker.ld startup.c main.c -o firmware.elf
arm-none-eabi-objcopy -O binary firmware.elf firmware.bin
st-flash write firmware.bin 0x08000000
	
**************************
(use plutot celui là pour compiler les 3 fichiers)
arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -O2 -ffreestanding 
-nostdlib -T linker.ld startup.c main.c -o firmware.elf
arm-none-eabi-objcopy -O binary firmware.elf firmware.bin
st-flash write firmware.bin 0x08000000


• Une	 empreinte mémoire minuscule (268 octets) : 
Regardez la ligne Attempting to write 268 (0x10c) bytes.
Votre programme complet (démarrage, pilote UART1 et contrôle 
LED) pèse seulement 268 octets (contre 10 à 30 Ko avec 
STM32CubeIDE/HAL), car vous n'avez embarqué aucune couche 
logicielle inutile.
• Correction de la taille RAM dans linker.ld : Votre sortie 
st-info indique 48 KiB SRAM (et 16 Ko de SRAM2 séparée). 
Pensez à remplacer LENGTH = 64K par LENGTH = 48K dans votre 
linker.ld pour éviter un dépassement mémoire si vous ajoutez 
beaucoup de variables globales plus tard.
• Précision de l'horloge MSI : Le STM32L432KC démarre par 
défaut sur son oscillateur interne MSI à 4 MHz (± 1%). À 
115200 bauds, 4 000 000 / 115 200 = 34.72 (arrondi à 35), ce 
qui donne une erreur de baud rate d'environ 0,8 % — largement 
dans la tolérance UART (± 2,5%).
**************************
cablage uart1 RP5-stm32
• RPi 5 Pin 8 (GPIO 14 / TX) → Nucleo D0 (PA10 / USART1_RX)
• RPi 5 Pin 10 (GPIO 15 / RX) → Nucleo D1 (PA9 / USART1_TX)
• RPi 5 Pin 6 (GND) → Nucleo GND

************************
2 terminal : screenshot+ terminal bazarre


https://share.google/aimode/ppzBE6c7ThgMTletW


//si usb   screen /dev/ttyACM0 9600
screen /dev/ttyAMA0 9600  //borchage fils dupont


sudo killall screen 2>/dev/null
