#include <stdint.h>

#define RCC_AHB2ENR   (*(volatile uint32_t *)0x4002104C)
#define RCC_APB2ENR   (*(volatile uint32_t *)0x40021060)

#define GPIOA_MODER   (*(volatile uint32_t *)0x48000000)
#define GPIOA_AFRH    (*(volatile uint32_t *)0x48000024)

#define GPIOB_MODER   (*(volatile uint32_t *)0x48000400)
#define GPIOB_ODR     (*(volatile uint32_t *)0x48000414)

#define USART1_CR1    (*(volatile uint32_t *)0x40013800)
#define USART1_BRR    (*(volatile uint32_t *)0x4001380C)
#define USART1_ISR    (*(volatile uint32_t *)0x4001381C)
#define USART1_RDR    (*(volatile uint32_t *)0x40013824)
#define USART1_TDR    (*(volatile uint32_t *)0x40013828)

int main(void) {
    /* 1. Allumer immédiatement la LED verte LD3 (PB3) */
    RCC_AHB2ENR |= (1 << 1);
    GPIOB_MODER &= ~(3 << 6);
    GPIOB_MODER |=  (1 << 6);
    GPIOB_ODR   |=  (1 << 3);

    /* 2. Initialiser USART1 sur PA9 (TX) et PA10 (RX) à 9600 bauds (ultra-stable) */
    RCC_AHB2ENR |= (1 << 0);
    RCC_APB2ENR |= (1 << 14);

    GPIOA_MODER &= ~((3 << 18) | (3 << 20));
    GPIOA_MODER |=  ((2 << 18) | (2 << 20));

    GPIOA_AFRH &= ~((0xF << 4) | (0xF << 8));
    GPIOA_AFRH |=  ((7 << 4)   | (7 << 8));

    /* 9600 bauds @ 4 MHz MSI : 4,000,000 / 9600 = 417 (0 % d'erreur) */
    USART1_BRR = 417;
    USART1_CR1 = (1 << 0) | (1 << 2) | (1 << 3);

    /* 3. Envoyer un message lisible */
    const char *msg = "STM32 OK !\r\n";
    while (*msg) {
        while (!(USART1_ISR & (1 << 7)));
        USART1_TDR = *msg++;
    }
    
    
    
    
    
    
    
    /* 4. Écho + clignotement de LD3 */
    /* 4. Réception des commandes RPi5 -> Pilotage MD25 */
    
    
    
    uint8_t vitesse_consigne = 40; // Vitesse par défaut (0 à 127)

    while (1) {
        if (USART1_ISR & (1 << 5)) {
            char c = (char)(USART1_RDR & 0xFF);
            GPIOB_ODR ^= (1 << 3); // Témoin visuel réception UART

            switch (c) {
                case 'F': /* AVANCER */
                    // md25_set_speeds(128 + vitesse_consigne, 128 + vitesse_consigne);
                    break;
                case 'B': /* RECULER */
                    // md25_set_speeds(128 - vitesse_consigne, 128 - vitesse_consigne);
                    break;
                case 'L': /* GAUCHE */
                    // md25_set_speeds(128 - vitesse_consigne, 128 + vitesse_consigne);
                    break;
                case 'R': /* DROITE */
                    // md25_set_speeds(128 + vitesse_consigne, 128 - vitesse_consigne);
                    break;
                case 'S': /* STOP URGENCE / RELÂCHEMENT */
                    // md25_set_speeds(128, 128);
                    break;
                default:
                    if (c >= '0' && c <= '9') {
                        vitesse_consigne = (uint8_t)((c - '0') * 12);
                    }
                    break;
            }
        }
    }
    
    
    */
}

