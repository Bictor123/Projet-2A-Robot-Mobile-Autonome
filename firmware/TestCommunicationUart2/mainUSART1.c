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
    
    
    
    
}

