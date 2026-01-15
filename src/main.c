#include "../include/app.h"


int main(int argc, char* argv[]) {


    proyeccion();


    char* json = leer_archivo_json("config/unidades.json");
    List* unidades = parsear_unidades_de_negocio(json);

    if (unidades == NULL) {
        printf("Error al cargar unidades.\n");
        return 1;
    }
    printf("Unidades cargadas: %d\n", list_size(unidades));


    Node* actual = unidades->head;
    

    t_inflacion inflacion = {
        .inflacion_mensual_rubro = 0.35,
        .mes_inicio = ENERO
    };


    
    Node* current = unidades->head;
    while (current != NULL) {

        t_unidad* u = (t_unidad*)current->data;
        aplicar_inflacion(u->anio_pasado, &(u->proyectado), inflacion);
        current = current->next;
    }


    const char* meses_nombres[] = {
        "Ene","Feb","Mar","Abr","May","Jun",
        "Jul","Ago","Sep","Oct","Nov","Dic"
    };
    
    //imprimir_unidades_de_negocio(unidades);
    
    total_anual_por_unidad(unidades);

    double total_anual_proy = total_anual_proyectado(unidades);

    printf("El total anual proyectado es de %.2f\n", total_anual_proy);

    
    //list_destroy(unidades); 
    return 0;
}

