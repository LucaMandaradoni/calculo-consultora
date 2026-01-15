#include "list.h"
#include <string.h>
#include "cJSON.h"
#include "json_utils.h"
#include "unidades_negocio.h"
#include <stdio.h>
#include <stdlib.h> 

#ifndef APP_H
#define APP_H

//acciones de usuario / CMD del JSON
#define CREATE  100
#define LOAD  101



//List* meses = [ENERO, FEBRERO, MARZO, ABRIL, MAYO, JUNIO, JULIO, AGOSTO, SEPTIEMBRE, OCTUBRE, NOVIEMBRE, DICIEMBRE];

//borrar este struc luego
typedef struct{
    char* nombre;       //ej dentista
    List* saldos_meses; //ej [100,200,300,400,500,600,700,800,900,1000,1100,1200]
    double total_anual;
    double rentabilidad_bruta_de_cada_canal;    //es un porcentaje input. porcentaje del margen del costo de la mercaderia
    double costo;                               //es aplicar el porcentaje de la rentabilidad bruta a la ganancia de la venta
}t_unidad_de_negocio;



char* leer_archivo_json(const char* path);





void run_app(void);


//proyeccion
void proyeccion();


List* parsear_unidades_de_negocio(const char* json_string);
void destruir_unidad_de_negocio(void* unidad);
void imprimir_lista_negocios(List* lista_negocios);

double sum_lista_negocios_por_mes(List* lista_negocios, int mes);
double sum_lista_negocios_por_unidad(Node* unaUnidad);


double total_de_ventas(List* unidades);
double porcentaje_de_la_venta(List* lista_negocios, double total);

double costo_unidad_de_negocio(t_unidad_de_negocio* una_unidad);
double costo_de_unidades_en_un_mes(List* unidad);



#endif
