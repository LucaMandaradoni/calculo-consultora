

#ifndef UNIDADES_H
#define UNIDADES_H


typedef enum{
    ENERO = 1, FEBRERO, MARZO, ABRIL, MAYO, JUNIO, JULIO, AGOSTO, SEPTIEMBRE, OCTUBRE, NOVIEMBRE, DICIEMBRE
}t_mes;

typedef struct{
    double ventas[12];
}t_ventas_mensuales;

typedef struct{
    char nombre[32];
    t_ventas_mensuales anio_pasado;
    t_ventas_mensuales proyectado;
    double total_anual_proyectado;

    t_ventas_mensuales costo_mensual;
    t_ventas_mensuales costo_proyectado;
}t_unidad;



typedef struct{
    double inflacion_mensual_rubro; //ej 0.35
    t_mes mes_inicio;               //ej ENERO
}t_inflacion;


void aplicar_inflacion(t_ventas_mensuales ventas_mensuales, t_ventas_mensuales* resultado, t_inflacion inflacion);

void cargar_lista_ventas(t_ventas_mensuales* anio_pasado);

void imprimir_unidades_de_negocio(List* unidades);

void total_anual_por_unidad(List* unidades);

double total_anual_proyectado(List* unidades);

#endif