KDIR ?=
ARCH ?= arm64
LLVM ?= 1
PYTHON ?= python3
KMI_LIST ?=
TARGET ?= android14-6.1-arm64-4k

.PHONY: all modules preflight clean
all: modules

preflight:
	@test -n "$(KDIR)" || { echo "ERROR: set KDIR to the matching, built kernel output directory" >&2; exit 2; }
	$(PYTHON) "$(CURDIR)/check_module_env.py" --kernel-out "$(KDIR)" --target "$(TARGET)" --llvm "$(LLVM)" --check-compiler $(if $(KMI_LIST),--kmi-list "$(KMI_LIST)")

modules: preflight
	$(MAKE) -C "$(KDIR)" M="$(CURDIR)" ARCH="$(ARCH)" LLVM="$(LLVM)" CONFIG_APPMEM_DEBUG=m modules

clean:
	@test -n "$(KDIR)" || { echo "ERROR: set KDIR" >&2; exit 2; }
	$(MAKE) -C "$(KDIR)" M="$(CURDIR)" ARCH="$(ARCH)" LLVM="$(LLVM)" clean
