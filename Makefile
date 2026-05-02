# # ===== Configuración =====
# CC_WIN   = x86_64-w64-mingw32-gcc
# CC_LINUX = gcc

# CFLAGS   = -Wall -Wextra -std=c11 -g -Iinclude
# LDFLAGS  = -lm

# BUILD    = build
# OBJ      = $(BUILD)/obj

# # ===== Fuentes =====
# CORE_SRC = src/core/empresas.c \
#            src/core/unidades.c \
#            src/core/list.c \
#            src/core/manejo_json.c \
#            src/core/cJSON.c

# APP_SRC  = src/app/main.c \
#            src/app/loops.c

# # ===== Targets =====
# .PHONY: all core core-win core-linux win linux clean

# all: core

# # ===== CORE para Linux (.so) =====
# core: core-linux

# core-linux:
# # 	@mkdir -p $(BUILD)
# 	@if not exist $(BUILD) mkdir $(BUILD)
	
# 	$(CC_LINUX) -fPIC -shared $(CORE_SRC) $(CFLAGS) -o $(BUILD)/libcore.so

# # ===== CORE para Windows (.dll) =====
# core-win:
# 	@mkdir -p $(BUILD)
# 	$(CC_WIN) -shared $(CORE_SRC) $(CFLAGS) -o $(BUILD)/libcore.dll

# # ===== Windows EXE (testing) =====
# win:
# 	@mkdir -p $(BUILD)
# 	$(CC_WIN) $(CORE_SRC) $(APP_SRC) $(CFLAGS) -o $(BUILD)/mi_programa.exe

# # ===== Linux EXE (valgrind) =====
# linux:
# 	@mkdir -p $(BUILD)
# 	$(CC_LINUX) $(CORE_SRC) $(APP_SRC) $(CFLAGS) $(LDFLAGS) -o $(BUILD)/mi_programa_linux

# # ===== Limpieza =====
# clean:
# 	rm -rf build





# ===== Configuración =====
CC_WIN   = gcc
CC_LINUX = gcc

CFLAGS   = -Wall -Wextra -std=c11 -g -Iinclude
LDFLAGS  = -lm

BUILD    = build

# ===== Fuentes =====
CORE_SRC = src/core/empresas.c \
           src/core/unidades.c \
           src/core/list.c \
           src/core/manejo_json.c \
           src/core/cJSON.c

# Detectar OS
ifeq ($(OS),Windows_NT)
    MKDIR = if not exist $(BUILD) mkdir $(BUILD)
    RM = rmdir /s /q $(BUILD)
    EXT = dll
else
    MKDIR = mkdir -p $(BUILD)
    RM = rm -rf $(BUILD)
    EXT = so
endif

# ===== Build =====
core:
	$(MKDIR)
ifeq ($(OS),Windows_NT)
	$(CC_WIN) -shared $(CORE_SRC) $(CFLAGS) -o $(BUILD)/libcore.dll
else
	$(CC_LINUX) -fPIC -shared $(CORE_SRC) $(CFLAGS) -o $(BUILD)/libcore.so
endif

clean:
	$(RM)