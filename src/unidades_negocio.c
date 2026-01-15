#include <stdio.h>
#include <stdlib.h>
#include "app.h"
//#include "unidades_negocio.h"




void aplicar_inflacion(
    t_ventas_mensuales ventas_mensuales,
    t_ventas_mensuales* resultado,
    t_inflacion inflacion
){

    double total = 0;

    for(int i = 0; i<12; i++){
  
        t_mes mes_actual = i + 1;
        double factor = 1.0;
  
        if(mes_actual >= inflacion.mes_inicio){
            factor *= (1.0 + inflacion.inflacion_mensual_rubro);
        }
        resultado->ventas[i] = factor* ventas_mensuales.ventas[i];
        
    }

}


void cargar_lista_ventas(t_ventas_mensuales* ventas){

    //HARDCODEADO, DEBO LLENARLO CON LA DATA DEL USER probablemente json
    ventas->ventas[0] = 800000;
    ventas->ventas[1] = 800000;
    ventas->ventas[2] = 800000;
    ventas->ventas[3] = 800000;
    ventas->ventas[4] = 800000;
    ventas->ventas[5] = 800000;
    ventas->ventas[6] = 800000;
    ventas->ventas[7] = 800000;
    ventas->ventas[8] = 800000;
    ventas->ventas[9] = 800000;
    ventas->ventas[10] = 800000;
    ventas->ventas[11] = 800000;


    //printf("las ventas dde enero son %.2f\n", ventas.ventas[0]);
    // for(int i; i<12; i++){
    //     ventas.ventas[i] = INPUTS
    // }
}






void destruir_unidad_de_negocio(void* data) {
    t_unidad_de_negocio* u = data;

    free(u->nombre);
    list_destroy(u->saldos_meses, free);
    free(u);
}

// void imprimir_lista_negocios(List* lista_negocios){
//     Node* current = lista_negocios->head;
//     while (current) {
//         t_unidad* unidad = (t_unidad*)current->data;
//         printf("Unidad: %s\n", unidad->nombre);

//         Node* n = unidad->anio_pasado->head;
//         while (n) {
//             printf("%.2f\n", *(double*)n->data);
//             n = n->next;
//         }

//         current = current->next;
//     }
// }


double sum_lista_negocios_por_mes(List* lista_negocios, int mes){

    //t_unidad_de_negocio* unidad = malloc(sizeof(t_unidad_de_negocio));
    Node* current = lista_negocios -> head;
    
    double sumatoria = 0;

    mes -= 1;

    while(current){
        
        t_unidad_de_negocio* unidad = (t_unidad_de_negocio*)current->data;

        double* elemento_a_sumar = (double*)list_get(unidad->saldos_meses, mes);

        if(elemento_a_sumar != NULL){
            printf("elem suma %.2f\n", *elemento_a_sumar);
            sumatoria += *elemento_a_sumar;
        }


        current = current->next;
    }
    printf("SE SUMO %2.f EN EL MES %d\n ", sumatoria, mes+1);
    return sumatoria;
}

double sum_lista_negocios_por_unidad(Node* unaUnidad){
    if (!unaUnidad) return 0;
    
    Node* current = unaUnidad;
    t_unidad_de_negocio* unidad = (t_unidad_de_negocio*)current->data;

    int cant_meses = list_size(unidad->saldos_meses);

    
    double sumatoria = list_sum(unidad->saldos_meses);

    printf("La unidad de negocio gano %2.f este anio\n", sumatoria);
    return sumatoria;
}



double total_de_ventas(List* unidades){

    List* totales_por_unidad = list_create();

    Node* current = unidades->head;
    double* valor_a_agregar = malloc(sizeof(double));

    while(current){
        double *valor_a_agregar = malloc(sizeof(double));
        *valor_a_agregar = sum_lista_negocios_por_unidad(current);
        list_append(totales_por_unidad, valor_a_agregar);



        current = current -> next;
    }

    double total = list_sum(totales_por_unidad);

    printf("TOTAL DE TODO %2.f \n", total);
    return total;

}

double porcentaje_de_la_venta(List* lista_negocios, double total){
    return sum_lista_negocios_por_unidad(lista_negocios->head)/total *100;
}


void imprimir_unidades_de_negocio(List* unidades){

    Node* actual = unidades->head;

    while (actual) {
        printf("--------------------------------\n");
        t_unidad* unidad  = (t_unidad*)actual->data;
        printf("Unidad: %s\n", unidad->nombre);

        for (int i = 0; i < 12; i++){
            
            printf("  Mes %d: %.2f\n", i + 1, unidad->anio_pasado.ventas[i]);
        }

        printf("\n--------------------------------\n");
        printf("VENTAS PROYECTADAS POR UNIDAD\n");

        
        for (int i = 0; i < 12; i++){
            
            printf("  Mes %d: %.2f\n", i + 1, unidad->proyectado.ventas[i]);
        }

        actual = actual->next;
    }

}

void total_anual_por_unidad(List* unidades){


    Node* printer = unidades->head;
    while (printer != NULL) {
        printf("--------------------------------\n");
        t_unidad* u = (t_unidad*)printer->data;
        double total_unidad = 0;

        printf("\nUNIDAD DE NEGOCIO: %s\n", u->nombre);
        
        // Bucle interno para los 12 meses de ESTA unidad
        for (int i = 0; i < 12; i++) {
            //printf("  %s: $%.2f\n", meses_nombres[i], u->proyectado.ventas[i]);
            total_unidad += u->proyectado.ventas[i];
        }
        
        u->total_anual_proyectado = total_unidad;
        printf("Total ventas proyectadas para (%s) es de: $%.2f\n", u->nombre, u->total_anual_proyectado);
        printf("--------------------------------\n");
        printer = printer->next;
    }
}

double total_anual_proyectado(List* unidades){

    Node* printer = unidades->head;
    double total = 0;
    while (printer != NULL) {
        t_unidad* u = (t_unidad*)printer->data;
        

        double valor_total = u->total_anual_proyectado;

        total += valor_total;
        
        //printf("total de %s es de %.2f\n", u->nombre, u->total_anual_proyectado);
        //printf("actual %.2f\n", total);
        //u->total_anual_proyectado = total;
        //printf("TOTAL ANUAL PROYECTADO TODAS LAS UNIDADES: $%.2f\n", u->nombre, u->total_anual_proyectado);
        //printf("--------------------------------\n");
        printer = printer->next;
    }

    
    return total;


}