#include "app.h"

#include <stdio.h>
#include <stdlib.h>

char* leer_archivo_json(const char* path) {
    FILE* file = fopen(path, "rb");
    if (!file) {
        perror("Error abriendo archivo JSON");
        return NULL;
    }

    // Ir al final
    fseek(file, 0, SEEK_END);
    long size = ftell(file);
    rewind(file);

    if (size <= 0) {
        fclose(file);
        return NULL;
    }

    char* buffer = malloc(size + 1);
    if (!buffer) {
        fclose(file);
        return NULL;
    }

    size_t read = fread(buffer, 1, size, file);
    buffer[read] = '\0';

    fclose(file);
    return buffer;
}


List* parsear_unidades_de_negocio(const char* json_text) {
    cJSON* root = cJSON_Parse(json_text);
    if (!root)
        return NULL;

    cJSON* array = cJSON_GetObjectItem(root, "unidades_de_negocio");
    if (!cJSON_IsArray(array)) {
        cJSON_Delete(root);
        return NULL;
    }

    List* unidades = list_create();

    cJSON* item;
    cJSON_ArrayForEach(item, array) {

        cJSON* nombre_json = cJSON_GetObjectItem(item, "nombre");
        cJSON* ventas_json = cJSON_GetObjectItem(item, "ventas_pasadas");

        if (!cJSON_IsString(nombre_json) || !cJSON_IsArray(ventas_json))
            continue;

        if (cJSON_GetArraySize(ventas_json) != 12)
            continue;

        t_unidad* unidad = malloc(sizeof(t_unidad));

        memset(unidad->nombre, 0, sizeof(unidad->nombre));

        strncpy(unidad -> nombre, nombre_json -> valuestring, 31);

        //*unidad->nombre = strdup(nombre_json->valuestring);

        for (int i = 0; i < 12; i++) {
            cJSON* mes = cJSON_GetArrayItem(ventas_json, i);
            if (!cJSON_IsNumber(mes)) {
                unidad->anio_pasado.ventas[i] = 0;
            } else {
                unidad->anio_pasado.ventas[i] = mes->valuedouble;
            }
        }

        list_append(unidades, unidad);
    }

    cJSON_Delete(root);
    return unidades;
}
