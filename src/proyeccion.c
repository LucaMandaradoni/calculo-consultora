#include "app.h"
#include <stdio.h>
#include <stdlib.h>
//#include "cJSON.h"

//PROYECCION:---------------------------------------------------------------------------------------------------------------
    
void proyeccion(){
    //inputs
    const float rent_neta_deseada_mensual = 1000000;       
    const float gasto_mensual = 315000;       
    const float margen = 0.25;  //porcentual
    const float dolar_blue = 1505;              
    const float cant_meses = 12.5;
                  
    //const float rent_neta_actual_mensual = 800000;

    //anualizar
    const float rent_neta_deseada_anual = rent_neta_deseada_mensual * cant_meses;
    const float gasto_anual = gasto_mensual * cant_meses;

    //const float rent_neta_actual_anual = rent_neta_actual_mensual * cant_meses;
    
    //rentabilidad
    const float rent_bruta_necesaria = rent_neta_deseada_anual + gasto_anual;
    
    //const float rent_bruta_actual = rent_neta_actual_anual + gasto_anual;
    
    //ventas necesarias
    const float ventas_anuales_necesarias = rent_bruta_necesaria / margen;
    const float ventas_mensuales_necesarias = (rent_neta_deseada_mensual + gasto_mensual) / margen;

    const float ventas_anuales_necesarias_usd = ventas_anuales_necesarias / dolar_blue;
    

    printf("Si desea tener una rentabilidad mensual de %.2f con margen del %.2f porciento sobre el costo debe...\n", rent_neta_deseada_mensual, margen*100);
    printf("Renta neta anual: $%.2f\n", rent_neta_deseada_anual);
    printf("Renta bruta necesaria: $%.2f\n", rent_bruta_necesaria);
    printf("Gasto anual: $%.2f\n", gasto_anual);
    printf("Ventas anuales necesarias: $%.2f\n", ventas_anuales_necesarias);
    printf("Ventas anuales necesarias en USD: %.2f\n", ventas_anuales_necesarias_usd);
    printf("Ventas mensuales necesarias: $%.2f\n", ventas_mensuales_necesarias);
}


