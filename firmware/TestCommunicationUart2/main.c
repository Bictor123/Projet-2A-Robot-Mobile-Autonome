#include <stdint.h>

#define RCC_AHB2ENR    (*(volatile uint32_t *)0x4002104C)
#define RCC_APB1ENR1   (*(volatile uint32_t *)0x40021058)

#define GPIOA_MODER    (*(volatile uint32_t *)0x48000000)
#define GPIOA_AFRL     (*(volatile uint32_t *)0x48000020)

#define GPIOB_MODER    (*(volatile uint32_t *)0x48000400)
#define GPIOB_ODR      (*(volatile uint32_t *)0x48000414)

#define USART2_CR1     (*(volatile uint32_t *)0x40004400)
#define USART2_BRR     (*(volatile uint32_t *)0x4000440C)
#define USART2_ISR     (*(volatile uint32_t *)0x4000441C)
#define USART2_RDR     (*(volatile uint32_t *)0x40004424)
#define USART2_TDR     (*(volatile uint32_t *)0x40004428)

int main(void) {
    /* 1. Allumer immédiatement la LED verte LD3 (PB3) */
    RCC_AHB2ENR |= (1 << 1);
    GPIOB_MODER &= ~(3 << 6);
    GPIOB_MODER |=  (1 << 6);
    GPIOB_ODR   |=  (1 << 3);

    /* 2. Initialiser USART2 sur PA2 (TX / A7) et PA3 (RX / A2) à 9600 bauds */
    RCC_AHB2ENR  |= (1 << 0);   // Horloge GPIOA
    RCC_APB1ENR1 |= (1 << 17);  // Horloge USART2 (bit 17 de APB1ENR1)
    
    /* Mode Alternate Function (10) pour PA2 (bits 4-5) et PA3 (bits 6-7) */
    GPIOA_MODER &= ~((3 << 4) | (3 << 6));
    GPIOA_MODER |=  ((2 << 4) | (2 << 6));

    /* AF7 (USART2) dans AFRL pour PA2 (bits 8-11) et PA3 (bits 12-15) */
    GPIOA_AFRL &= ~((0xF << 8) | (0xF << 12));
    GPIOA_AFRL |=  ((7 << 8)   | (7 << 12));

    /* 9600 bauds @ 4 MHz MSI : 4,000,000 / 9600 = 417 */
    USART2_BRR = 417;
    USART2_CR1 = (1 << 0) | (1 << 2) | (1 << 3); // UE, RE, TE

    /* 3. Envoyer un message lisible */
    const char *msg = "STM32 USART2 OK !\r\n";
    while (*msg) {
        while (!(USART2_ISR & (1 << 7)));
        USART2_TDR = *msg++;
    }
}
