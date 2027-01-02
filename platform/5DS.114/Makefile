MODEL = 5DS
FW_VERSION = 114

TOP_DIR = ../..

AUTOEXEC_BASE = 0x800000
FIR_BASE = 0x800120

FIRMWARE_ID = 0x80000382
MAIN_FIRMWARE_ADDR = 0xFE0A0000

# user_mem_start from cstart struct. Align to 0x10 up
RESTARTSTART = 0x1cc400

# Cortex R4
CFLAGS_PLATFORM += -mlong-calls
PLATFORM_ARCH = armv7-r

# Refuse mixed model, memory layout and architecture overrides at parse time.
ifneq ($(MODEL).$(FW_VERSION):$(FIRMWARE_ID):$(MAIN_FIRMWARE_ADDR):$(RESTARTSTART):$(AUTOEXEC_BASE):$(PLATFORM_ARCH),5DS.114:0x80000382:0xFE0A0000:0x1cc400:0x800000:armv7-r)
$(error 5DS.114 requires the reviewed 5DS identity and address layout)
endif

ML_BOOT_OBJ = boot-d678.o
ML_BITRATE_OBJ = recording-guard.o
# The optional bootblock writer assumes a second SD device pointer.
# On 5DS.114 that word is a controller handle. File I/O uses fio-ml.o.
ML_BOOTFLAGS_OBJ = n
ML_FPS_TIMER_OBJ =
ML_FPS_OBJ = fps-readonly.o
ML_EDMAC_OBJ = edmac-readonly.o
# The generic module loader creates LOADING.LCK and executes card code.
# Keep the 5DS inventory read-only until both are reviewed separately.
ifneq ($(filter y,$(CONFIG_MODULES) $(CONFIG_TCC)),)
$(error 5DS.114 supports module discovery only)
endif
override CONFIG_MODULES = n
override CONFIG_TCC = n
ML_SRC_EXTRA_OBJS += $(BUILD_DIR)/startup-settings.o $(BUILD_DIR)/startup-resources.o
ML_SRC_EXTRA_OBJS += $(BUILD_DIR)/display.o
# These names have no users or providers in the 5DS application. Forcing
# them with ld -u leaves undefined entries in an otherwise linked ELF.
ML_UNAVAILABLE_EXPORTS = strtof localeconv strerror strpbrk strspn memchr

include ../Makefile
# Only the ordinary application runs the full set of callbacks.
$(BUILD_DIR)/magiclantern: private LFLAGS += --wrap=create_named_semaphore --wrap=msg_queue_create
# The normal assembler rule does not inherit the C firmware address.
$(BUILD_DIR)/stubs.o: AFLAGS += -DMAIN_FIRMWARE_ADDR=$(MAIN_FIRMWARE_ADDR)
ifneq ($(filter bootflags.o,$(notdir $(ML_OBJS))),)
$(error 5DS.114 does not support writing card bootblocks)
endif
ifneq ($(ML_EDMAC_OBJ),edmac-readonly.o)
$(error 5DS.114 requires the mirror-only EDMAC reader)
endif
.DEFAULT_GOAL := $(BUILD_DIR)/cam_complete

# Opt-in, offline loader diagnostics. The platform's default build is upstream's.
PRISM_OUT ?= $(CURDIR)/build/prism-v6
PRISM_TREE ?= $(abspath $(TOP_DIR)/../prism)
ROM ?= $(PRISM_TREE)/research/5ds/roms/1.1.4/ROM1.BIN
export PRISM_TREE ROM
.PHONY: prism-diagnostics prism-validate prism-test
prism-diagnostics:
	GMAKE="$(MAKE_COMMAND)" ./diagnostics/build.sh "$(PRISM_OUT)"
prism-validate:
	python3 -B diagnostics/validate.py "$(PRISM_OUT)" "$(ROM)"
prism-test:
	OUT="$(PRISM_OUT)" python3 -B diagnostics/test_validate.py ValidatorTests

PRISM_V7_OUT ?= $(CURDIR)/build/prism-v7a
.PHONY: prism-v7a prism-v7a-validate prism-v7a-test
prism-v7a:
	GMAKE="$(MAKE_COMMAND)" ./diagnostics/build.sh "$(PRISM_V7_OUT)" v7a
prism-v7a-validate:
	python3 -B diagnostics/validate.py --v7a "$(PRISM_V7_OUT)" "$(ROM)"
prism-v7a-test:
	OUT="$(PRISM_V7_OUT)" python3 -B diagnostics/test_validate.py V7Tests

PRISM_V7B_OUT ?= $(CURDIR)/build/prism-v7b
.PHONY: prism-v7b prism-v7b-validate prism-v7b-test
prism-v7b:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7B_OUT)" v7b
prism-v7b-validate:
	python3 -B diagnostics/validate.py --v7b "$(PRISM_V7B_OUT)" "$(ROM)"
prism-v7b-test:
	OUT="$(PRISM_V7B_OUT)" python3 -B diagnostics/test_validate.py V7bTests V7bBundleTests

PRISM_V7C_OUT ?= $(CURDIR)/build/prism-v7c
.PHONY: prism-v7c prism-v7c-validate prism-v7c-test
prism-v7c:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7C_OUT)" v7c
prism-v7c-validate:
	python3 -B diagnostics/validate.py --v7c "$(PRISM_V7C_OUT)" "$(ROM)"
prism-v7c-test:
	OUT="$(PRISM_V7C_OUT)" python3 -B diagnostics/test_validate.py V7cTests V7cBundleTests

PRISM_V7D_OUT ?= $(CURDIR)/build/prism-v7d
.PHONY: prism-v7d prism-v7d-validate prism-v7d-test
prism-v7d:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7D_OUT)" v7d
prism-v7d-validate:
	python3 -B diagnostics/validate.py --v7d "$(PRISM_V7D_OUT)" "$(ROM)"
prism-v7d-test:
	OUT="$(PRISM_V7D_OUT)" python3 -B diagnostics/test_validate.py V7dTests V7dBundleTests

PRISM_V7E_OUT ?= $(CURDIR)/build/prism-v7e
.PHONY: prism-v7e prism-v7e-validate prism-v7e-test
prism-v7e:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7E_OUT)" v7e
prism-v7e-validate:
	python3 -B diagnostics/validate.py --v7e "$(PRISM_V7E_OUT)" "$(ROM)"
prism-v7e-test:
	OUT="$(PRISM_V7E_OUT)" python3 -B diagnostics/test_validate.py V7eTests V7eBundleTests

PRISM_V7F_OUT ?= $(CURDIR)/build/prism-v7f
.PHONY: prism-v7f prism-v7f-validate prism-v7f-test
prism-v7f:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7F_OUT)" v7f
prism-v7f-validate:
	python3 -B diagnostics/validate.py --v7f "$(PRISM_V7F_OUT)" "$(ROM)"
prism-v7f-test:
	OUT="$(PRISM_V7F_OUT)" python3 -B diagnostics/test_validate.py V7fTests V7fBundleTests

PRISM_V7G_OUT ?= $(CURDIR)/build/prism-v7g
.PHONY: prism-v7g prism-v7g-validate prism-v7g-test
prism-v7g:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7G_OUT)" v7g
prism-v7g-validate:
	python3 -B diagnostics/validate.py --v7g "$(PRISM_V7G_OUT)" "$(ROM)"
prism-v7g-test:
	OUT="$(PRISM_V7G_OUT)" python3 -B diagnostics/test_validate.py V7gTests V7gBundleTests

PRISM_V7H_OUT ?= $(CURDIR)/build/prism-v7h
.PHONY: prism-v7h prism-v7h-validate prism-v7h-test
prism-v7h:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7H_OUT)" v7h
prism-v7h-validate:
	python3 -B diagnostics/validate.py --v7h "$(PRISM_V7H_OUT)" "$(ROM)"
prism-v7h-test:
	OUT="$(PRISM_V7H_OUT)" python3 -B diagnostics/test_validate.py V7hTests V7hBundleTests

PRISM_V7I_OUT ?= $(CURDIR)/build/prism-v7i
.PHONY: prism-v7i prism-v7i-validate prism-v7i-test
prism-v7i:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7I_OUT)" v7i
prism-v7i-validate:
	python3 -B diagnostics/validate.py --v7i "$(PRISM_V7I_OUT)" "$(ROM)"
prism-v7i-test:
	OUT="$(PRISM_V7I_OUT)" python3 -B diagnostics/test_validate.py V7iTests V7iBundleTests

PRISM_V7J_OUT ?= $(CURDIR)/build/prism-v7j
.PHONY: prism-v7j prism-v7j-validate prism-v7j-test
prism-v7j:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7J_OUT)" v7j
prism-v7j-validate:
	python3 -B diagnostics/validate.py --v7j "$(PRISM_V7J_OUT)" "$(ROM)"
prism-v7j-test:
	OUT="$(PRISM_V7J_OUT)" python3 -B diagnostics/test_validate.py V7jTests V7jBundleTests

PRISM_V7K_OUT ?= $(CURDIR)/build/prism-v7k
.PHONY: prism-v7k prism-v7k-validate prism-v7k-test
prism-v7k:
	GMAKE="$(MAKE_COMMAND)" bash ./diagnostics/build.sh "$(PRISM_V7K_OUT)" v7k
prism-v7k-validate:
	python3 -B diagnostics/validate.py --v7k "$(PRISM_V7K_OUT)" "$(ROM)"
prism-v7k-test:
	OUT="$(PRISM_V7K_OUT)" python3 -B diagnostics/test_validate.py V7kTests V7kBundleTests

# Opt-in offline task build. Never publishes to the normal autoexec path.
PRISM_PHASE4_OUT ?= $(CURDIR)/build/prism-phase4
.PHONY: prism-phase4 prism-phase4-validate prism-phase4-test
prism-phase4:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build.py "$(PRISM_PHASE4_OUT)" "$(ROM)"
prism-phase4-validate:
	python3 -B phase4/verify.py "$(PRISM_PHASE4_OUT)" "$(ROM)"
prism-phase4-test:
	python3 -B phase4/test_bundle.py "$(PRISM_PHASE4_OUT)"
	python3 -B phase4/replay.py "$(PRISM_PHASE4_OUT)"

# V10 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V10_OUT ?= $(CURDIR)/build/prism-v10
.PHONY: prism-v10 prism-v10-validate prism-v10-test
prism-v10:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v10.py "$(PRISM_V10_OUT)" "$(ROM)"
prism-v10-validate:
	python3 -B phase4/verify_v10.py "$(PRISM_V10_OUT)" "$(ROM)"
prism-v10-test:
	python3 -B phase4/test_v10.py "$(PRISM_V10_OUT)" "$(ROM)"

# V11 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V11_OUT ?= $(CURDIR)/build/prism-v11
.PHONY: prism-v11 prism-v11-validate prism-v11-test
prism-v11:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v11.py "$(PRISM_V11_OUT)" "$(ROM)"
prism-v11-validate:
	python3 -B phase4/verify_v11.py "$(PRISM_V11_OUT)" "$(ROM)"
prism-v11-test:
	python3 -B phase4/test_v11.py "$(PRISM_V11_OUT)" "$(ROM)"

# V12 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V12_OUT ?= $(CURDIR)/build/prism-v12
.PHONY: prism-v12 prism-v12-validate prism-v12-test
prism-v12:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v12.py "$(PRISM_V12_OUT)" "$(ROM)"
prism-v12-validate:
	python3 -B phase4/verify_v12.py "$(PRISM_V12_OUT)" "$(ROM)"
prism-v12-test:
	python3 -B phase4/test_v12.py "$(PRISM_V12_OUT)" "$(ROM)"

# V13 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V13_OUT ?= $(CURDIR)/build/prism-v13
.PHONY: prism-v13 prism-v13-validate prism-v13-test
prism-v13:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v13.py "$(PRISM_V13_OUT)" "$(ROM)"
prism-v13-validate:
	python3 -B phase4/verify_v13.py "$(PRISM_V13_OUT)" "$(ROM)"
prism-v13-test:
	python3 -B phase4/test_v13.py "$(PRISM_V13_OUT)" "$(ROM)"

# V14 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V14_OUT ?= $(CURDIR)/build/prism-v14
.PHONY: prism-v14 prism-v14-validate prism-v14-test
prism-v14:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v14.py "$(PRISM_V14_OUT)" "$(ROM)"
prism-v14-validate:
	python3 -B phase4/verify_v14.py "$(PRISM_V14_OUT)" "$(ROM)"
prism-v14-test:
	python3 -B phase4/test_v14.py "$(PRISM_V14_OUT)" "$(ROM)"

# V15 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V15_OUT ?= $(CURDIR)/build/prism-v15
.PHONY: prism-v15 prism-v15-validate prism-v15-test
prism-v15:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v15.py "$(PRISM_V15_OUT)" "$(ROM)"
prism-v15-validate:
	python3 -B phase4/verify_v15.py "$(PRISM_V15_OUT)" "$(ROM)"
prism-v15-test:
	python3 -B phase4/test_v15.py "$(PRISM_V15_OUT)" "$(ROM)"

# V16 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V16_OUT ?= $(CURDIR)/build/prism-v16
.PHONY: prism-v16 prism-v16-validate prism-v16-test
prism-v16:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v16.py "$(PRISM_V16_OUT)" "$(ROM)"
prism-v16-validate:
	python3 -B phase4/verify_v16.py "$(PRISM_V16_OUT)" "$(ROM)"
prism-v16-test:
	python3 -B phase4/test_v16.py "$(PRISM_V16_OUT)" "$(ROM)"

# V17 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V17_OUT ?= $(CURDIR)/build/prism-v17
.PHONY: prism-v17 prism-v17-validate prism-v17-test
prism-v17:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v17.py "$(PRISM_V17_OUT)" "$(ROM)"
prism-v17-validate:
	python3 -B phase4/verify_v17.py "$(PRISM_V17_OUT)" "$(ROM)"
prism-v17-test:
	python3 -B phase4/test_v17.py "$(PRISM_V17_OUT)" "$(ROM)"

# V18 lives only in a fresh build tree. The ordinary target never enables it.
PRISM_V18_OUT ?= $(CURDIR)/build/prism-v18
.PHONY: prism-v18 prism-v18-validate prism-v18-test
prism-v18:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v18.py "$(PRISM_V18_OUT)" "$(ROM)"
prism-v18-validate:
	python3 -B phase4/verify_v18.py "$(PRISM_V18_OUT)" "$(ROM)"
prism-v18-test:
	python3 -B phase4/test_v18.py "$(PRISM_V18_OUT)" "$(ROM)"
	python3 -B phase4/test_first_display.py "$(PRISM_V18_OUT)" "$(ROM)"
	python3 -B phase4/test_early_shutdown.py "$(PRISM_V18_OUT)" "$(ROM)"

# V19 keeps the packaged startup service replay isolated from ordinary builds.
PRISM_V19_OUT ?= $(CURDIR)/build/prism-v19
.PHONY: prism-v19 prism-v19-validate prism-v19-test
prism-v19:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v19.py "$(PRISM_V19_OUT)" "$(ROM)"
prism-v19-validate:
	python3 -B phase4/verify_v19.py "$(PRISM_V19_OUT)" "$(ROM)"
prism-v19-test:
	python3 -B phase4/test_v19.py "$(PRISM_V19_OUT)" "$(ROM)"

# V20 keeps the file, registration and timer replay isolated from ordinary builds.
PRISM_V20_OUT ?= $(CURDIR)/build/prism-v20
.PHONY: prism-v20 prism-v20-validate prism-v20-test
prism-v20:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v20.py "$(PRISM_V20_OUT)" "$(ROM)"
prism-v20-validate:
	python3 -B phase4/verify_v20.py "$(PRISM_V20_OUT)" "$(ROM)"
prism-v20-test:
	python3 -B phase4/test_v20.py "$(PRISM_V20_OUT)" "$(ROM)"

# V21 keeps the power queue replay isolated from ordinary builds.
PRISM_V21_OUT ?= $(CURDIR)/build/prism-v21
.PHONY: prism-v21 prism-v21-validate prism-v21-test
prism-v21:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v21.py "$(PRISM_V21_OUT)" "$(ROM)"
prism-v21-validate:
	python3 -B phase4/verify_v21.py "$(PRISM_V21_OUT)" "$(ROM)"
prism-v21-test:
	python3 -B phase4/test_v21.py "$(PRISM_V21_OUT)" "$(ROM)"

# V22 keeps the shutdown and display replay isolated from ordinary builds.
PRISM_V22_OUT ?= $(CURDIR)/build/prism-v22
.PHONY: prism-v22 prism-v22-validate prism-v22-test
prism-v22:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v22.py "$(PRISM_V22_OUT)" "$(ROM)"
prism-v22-validate:
	python3 -B phase4/verify_v22.py "$(PRISM_V22_OUT)" "$(ROM)"
prism-v22-test:
	python3 -B phase4/test_v22.py "$(PRISM_V22_OUT)" "$(ROM)"

# V23 keeps the first menu guard out of ordinary application builds.
PRISM_V23_OUT ?= $(CURDIR)/build/prism-v23
.PHONY: prism-v23 prism-v23-validate prism-v23-test
prism-v23:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v23.py "$(PRISM_V23_OUT)" "$(ROM)"
prism-v23-validate:
	python3 -B phase4/verify_v23.py "$(PRISM_V23_OUT)" "$(ROM)"
prism-v23-test:
	python3 -B phase4/test_v23.py "$(PRISM_V23_OUT)" "$(ROM)"

# V24 checks shutdown during the active paint and subsequent retirement.
PRISM_V24_OUT ?= $(CURDIR)/build/prism-v24
.PHONY: prism-v24 prism-v24-validate prism-v24-test
prism-v24:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v24.py "$(PRISM_V24_OUT)" "$(ROM)"
prism-v24-validate:
	python3 -B phase4/verify_v24.py "$(PRISM_V24_OUT)" "$(ROM)"
prism-v24-test:
	python3 -B phase4/test_v24.py "$(PRISM_V24_OUT)" "$(ROM)"
	python3 -B phase4/test_cancel_paint.py "$(PRISM_V24_OUT)" "$(ROM)"
	python3 -B phase4/test_active_redraw.py "$(PRISM_V24_OUT)" "$(ROM)"

# V25 checks canceled requests and controller delivery.
PRISM_V25_OUT ?= $(CURDIR)/build/prism-v25
.PHONY: prism-v25 prism-v25-validate prism-v25-test
prism-v25:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v25.py "$(PRISM_V25_OUT)" "$(ROM)"
prism-v25-validate:
	python3 -B phase4/verify_v25.py "$(PRISM_V25_OUT)" "$(ROM)"
prism-v25-test:
	python3 -B phase4/test_v25.py "$(PRISM_V25_OUT)" "$(ROM)"
	python3 -B phase4/test_cancel_controller.py "$(PRISM_V25_OUT)" "$(ROM)"
	python3 -B phase4/test_manager_order.py "$(PRISM_V25_OUT)" "$(ROM)"

# V26 checks property delivery before shutdown dispatch.
PRISM_V26_OUT ?= $(CURDIR)/build/prism-v26
.PHONY: prism-v26 prism-v26-validate prism-v26-test
prism-v26:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v26.py "$(PRISM_V26_OUT)" "$(ROM)"
prism-v26-validate:
	python3 -B phase4/verify_v26.py "$(PRISM_V26_OUT)" "$(ROM)"
prism-v26-test:
	python3 -B phase4/test_v26.py "$(PRISM_V26_OUT)" "$(ROM)"
	python3 -B phase4/test_receiver.py "$(PRISM_V26_OUT)" "$(ROM)"
	python3 -B phase4/test_receiver_batch.py "$(PRISM_V26_OUT)" "$(ROM)"
	python3 -B phase4/test_receiver_reply.py "$(PRISM_V26_OUT)" "$(ROM)"

# V27 checks sender state during normal shutdown.
PRISM_V27_OUT ?= $(CURDIR)/build/prism-v27
.PHONY: prism-v27 prism-v27-validate prism-v27-test
prism-v27:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v27.py "$(PRISM_V27_OUT)" "$(ROM)"
prism-v27-validate:
	python3 -B phase4/verify_v27.py "$(PRISM_V27_OUT)" "$(ROM)"
prism-v27-test:
	python3 -B phase4/test_v27.py "$(PRISM_V27_OUT)" "$(ROM)"
	python3 -B phase4/test_sender_defaults.py "$(PRISM_V27_OUT)" "$(ROM)"
	python3 -B phase4/test_sender_cancel.py "$(PRISM_V27_OUT)" "$(ROM)"
	python3 -B phase4/test_sender_followup.py "$(PRISM_V27_OUT)" "$(ROM)"

# V28 checks shutdown ordering on the peer link.
PRISM_V28_OUT ?= $(CURDIR)/build/prism-v28
.PHONY: prism-v28 prism-v28-validate prism-v28-test
prism-v28:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v28.py "$(PRISM_V28_OUT)" "$(ROM)"
prism-v28-validate:
	python3 -B phase4/verify_v28.py "$(PRISM_V28_OUT)" "$(ROM)"
prism-v28-test:
	python3 -B phase4/test_v28.py "$(PRISM_V28_OUT)" "$(ROM)"
	python3 -B phase4/test_peer_link.py "$(PRISM_V28_OUT)" "$(ROM)"
	python3 -B phase4/test_peer_reply.py "$(PRISM_V28_OUT)" "$(ROM)"
	python3 -B phase4/test_peer_words.py "$(PRISM_V28_OUT)" "$(ROM)"

# V29 tracks the owner of normal stop callbacks.
PRISM_V29_OUT ?= $(CURDIR)/build/prism-v29
.PHONY: prism-v29 prism-v29-validate prism-v29-test
prism-v29:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v29.py "$(PRISM_V29_OUT)" "$(ROM)"
prism-v29-validate:
	python3 -B phase4/verify_v29.py "$(PRISM_V29_OUT)" "$(ROM)"
prism-v29-test:
	python3 -B phase4/test_v29.py "$(PRISM_V29_OUT)" "$(ROM)"
	python3 -B phase4/test_ownership.py "$(PRISM_V29_OUT)" "$(ROM)"
	python3 -B phase4/test_owned_post.py "$(PRISM_V29_OUT)" "$(ROM)"
	python3 -B phase4/test_owner_limits.py "$(PRISM_V29_OUT)" "$(ROM)"
	python3 -B phase4/test_bound_abort.py "$(PRISM_V29_OUT)" "$(ROM)"
	python3 -B phase4/test_owned_wait.py "$(PRISM_V29_OUT)" "$(ROM)"

# One isolated application profile. No V9 flags in the normal object tree.
PRISM_V9_OUT ?= $(CURDIR)/build/prism-v9
.PHONY: prism-v9 prism-v9-validate prism-v9-test
prism-v9:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v9.py "$(PRISM_V9_OUT)" "$(ROM)"
prism-v9-validate:
	python3 -B phase4/verify_v9.py "$(PRISM_V9_OUT)" "$(ROM)"
prism-v9-test:
	python3 -B phase4/test_v9.py "$(PRISM_V9_OUT)" "$(ROM)"

# V8a uses a separate output and never updates a mounted volume.
PRISM_V8A_OUT ?= $(CURDIR)/build/prism-v8a
.PHONY: prism-v8a prism-v8a-validate prism-v8a-test
prism-v8a:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build.py "$(PRISM_V8A_OUT)" "$(ROM)" --v8a
prism-v8a-validate:
	python3 -B phase4/verify_v8a.py "$(PRISM_V8A_OUT)" "$(ROM)"
prism-v8a-test:
	python3 -B phase4/test_v8a.py "$(PRISM_V8A_OUT)" "$(ROM)"

# Delayed marker. Keep both versioned outputs separate from normal builds.
PRISM_V8B_OUT ?= $(CURDIR)/build/prism-v8b
.PHONY: prism-v8b prism-v8b-validate prism-v8b-test
prism-v8b:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build.py "$(PRISM_V8B_OUT)" "$(ROM)" --v8b
prism-v8b-validate:
	python3 -B phase4/verify_v8a.py "$(PRISM_V8B_OUT)" "$(ROM)" --v8b
prism-v8b-test:
	python3 -B phase4/test_v8a.py "$(PRISM_V8B_OUT)" "$(ROM)" --v8b

# Same prerequisites as ../Makefile's magiclantern link, without packaging.
.PHONY: prism-phase4-compile prism-phase4-platform-test
prism-phase4-compile: $(ML_LD_SCRIPT) $(ML_ENTRY_OBJ) $(ML_OBJS) $(ML_LIBC) | $(BUILD_DIR)
	@echo "5DS.114 application objects compiled"
prism-phase4-platform-test: prism-phase4-compile
	python3 -B phase4/check_platform.py "$(BUILD_DIR)" "$(ROM)"

.PHONY: prism-phase4-services-test
prism-phase4-services-test: prism-phase4-platform-test
	python3 -B phase4/test_services.py "$(ROM)"

.PHONY: prism-phase4-application-check prism-phase4-application-test
prism-phase4-application-check: prism-phase4-platform-test $(BUILD_DIR)/autoexec.bin
	python3 -B phase4/check_application.py "$(BUILD_DIR)" "$(ROM)" $(ML_OBJS)
prism-phase4-application-test: prism-phase4-application-check
	python3 -B phase4/test_identity.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_application.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_worker.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_fonts.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_settings.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_callbacks.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_queues.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_tasks.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_screen.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_display.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_delivery.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_menu.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_teardown.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_cycles.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_dual.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_interfaces.py "$(BUILD_DIR)" "$(ROM)"
	python3 -B phase4/test_integration.py "$(BUILD_DIR)" "$(ROM)"

$(BUILD_DIR)/engine-test.o: phase4/test_engine.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -c $< -o $@
$(BUILD_DIR)/engine-test.elf: $(BUILD_DIR)/engine-test.o $(BUILD_DIR)/edmac-readonly.o
	$(LD) -N -Ttext=0x100000 -e test_engine -o $@ $^
.PHONY: prism-phase4-engine-test
prism-phase4-engine-test: prism-phase4-platform-test $(BUILD_DIR)/engine-test.elf
	python3 -B phase4/test_engine.py "$(ROM)" "$(BUILD_DIR)/engine-test.elf"

$(BUILD_DIR)/card-test.o: phase4/test_card_paths.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/card-test.elf: $(BUILD_DIR)/card-test.o $(BUILD_DIR)/debug-stdio.o $(BUILD_DIR)/stubs.o $(ML_LIBC)
	$(LD) -N -Ttext=0x100000 -e test_card_paths --gc-sections -o $@ $^
.PHONY: prism-phase4-card-test
prism-phase4-card-test: prism-phase4-platform-test $(BUILD_DIR)/card-test.elf
	python3 -B phase4/test_card.py "$(ROM)" "$(BUILD_DIR)/card-test.elf"

.PHONY: prism-phase4-gui-test
prism-phase4-gui-test: prism-phase4-platform-test $(BUILD_DIR)/gui-test.elf
	python3 -B phase4/test_gui.py "$(ROM)"
	python3 -B phase4/run_fixture.py "$(BUILD_DIR)/gui-test.elf"

$(BUILD_DIR)/gui-test.o: phase4/test_gui.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/gui-test-dialog.o: $(SRC_DIR)/dialog_test.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/gui-test.elf: $(BUILD_DIR)/gui-test.o $(BUILD_DIR)/gui-test-dialog.o
	$(LD) -N -Ttext=0x100000 -e test_gui --gc-sections -o $@ $^

# Keep fixture objects separate from both application and task builds.
$(BUILD_DIR)/dispatch-test.o: phase4/test_dispatch.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/dispatch-test.elf: $(BUILD_DIR)/dispatch-test.o $(BUILD_DIR)/stubs.o phase4/test_dispatch.lds
	$(LD) -N -Ttext=0x100000 -T phase4/test_dispatch.lds -e test_dispatch --gc-sections -o $@ $(filter %.o,$^)
.PHONY: prism-phase4-dispatch-test
prism-phase4-dispatch-test: prism-phase4-platform-test $(BUILD_DIR)/dispatch-test.elf
	python3 -B phase4/test_dispatch.py "$(ROM)" "$(BUILD_DIR)/dispatch-test.elf"

$(BUILD_DIR)/debug-test.o: phase4/test_debug.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/debug-stdio.o: $(SRC_DIR)/stdio.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/debug-test.elf: $(BUILD_DIR)/debug-test.o $(BUILD_DIR)/debug-stdio.o $(BUILD_DIR)/stubs.o
	$(LD) -N -Ttext=0x100000 -e test_debug --gc-sections -o $@ $^
.PHONY: prism-phase4-debug-test
prism-phase4-debug-test: prism-phase4-platform-test $(BUILD_DIR)/debug-test.elf
	python3 -B phase4/test_debug.py "$(ROM)" "$(BUILD_DIR)/debug-test.elf"

$(BUILD_DIR)/clock-test.o: phase4/test_clock.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/clock-test.elf: $(BUILD_DIR)/clock-test.o $(BUILD_DIR)/stubs.o
	$(LD) -N -Ttext=0x100000 -e test_clock --gc-sections -o $@ $^
$(BUILD_DIR)/fade-test.o: phase4/test_fade.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/fade-test.elf: $(BUILD_DIR)/fade-test.o
	$(LD) -N -Ttext=0x100000 -e test_fade --gc-sections -o $@ $^
.PHONY: prism-phase4-clock-test
prism-phase4-clock-test: prism-phase4-platform-test $(BUILD_DIR)/clock-test.elf $(BUILD_DIR)/fade-test.elf
	python3 -B phase4/test_clock.py "$(ROM)" "$(BUILD_DIR)/clock-test.elf" "$(BUILD_DIR)/fade-test.elf"

$(BUILD_DIR)/property-test.o: phase4/test_properties.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/property-test-lens.o: $(SRC_DIR)/lens.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/property-test.elf: $(BUILD_DIR)/property-test.o $(BUILD_DIR)/property.o $(BUILD_DIR)/cfn.o $(BUILD_DIR)/property-test-lens.o phase4/test_properties.lds
	$(LD) -N -Ttext=0x100000 -T phase4/test_properties.lds -e test_properties --gc-sections -o $@ $(filter %.o,$^)
.PHONY: prism-phase4-property-test
prism-phase4-property-test: prism-phase4-platform-test $(BUILD_DIR)/property-test.elf
	python3 -B phase4/test_properties.py "$(ROM)"
	python3 -B phase4/run_fixture.py "$(BUILD_DIR)/property-test.elf"

$(BUILD_DIR)/video-test.o: phase4/test_video.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/video-test-%.o: %.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/video-test.elf: $(BUILD_DIR)/video-test.o $(BUILD_DIR)/video-test-fps-readonly.o $(BUILD_DIR)/video-test-recording-guard.o
	$(LD) -N -Ttext=0x100000 -e test_video --gc-sections -o $@ $^
.PHONY: prism-phase4-video-test
prism-phase4-video-test: $(BUILD_DIR)/video-test.elf
	python3 -B phase4/test_video.py "$<"

$(BUILD_DIR)/io-test.o: phase4/test_io.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/io-test-fio.o: $(SRC_DIR)/fio-ml.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(CDEPS_FLAGS) $(INCLUDE_ARGS) -ffunction-sections -fdata-sections -c $< -o $@
$(BUILD_DIR)/io-test.elf: $(BUILD_DIR)/io-test.o $(BUILD_DIR)/io-test-fio.o
	$(LD) -N -Ttext=0x100000 -e test_io --gc-sections -o $@ $^
.PHONY: prism-phase4-io-test
prism-phase4-io-test: $(BUILD_DIR)/io-test.elf
	python3 -B phase4/run_fixture.py "$<"

# Isolated test executables. No dependency from camera images or packaging.
PRISM_LCD_DIR ?= $(BUILD_DIR)
.PHONY: prism-lcd-fixture prism-lcd-test
prism-lcd-fixture: $(PRISM_LCD_DIR)/lcd-test.elf $(PRISM_LCD_DIR)/lcd-present.elf
$(PRISM_LCD_DIR)/lcd-test.o: phase4/lcd_packet.c
	@mkdir -p "$(@D)"
	$(CC) -Os -Wall -Wextra -Werror -march=armv7-r -marm -ffreestanding -fno-builtin -ffunction-sections -c "$<" -o "$@"
$(PRISM_LCD_DIR)/lcd-test.elf: $(PRISM_LCD_DIR)/lcd-test.o
	$(LD) -N -Ttext=0x100000 -e lcd_packet --gc-sections -o "$@" "$<"
$(PRISM_LCD_DIR)/lcd-present.elf: $(PRISM_LCD_DIR)/lcd-test.o
	$(LD) -N -Ttext=0x100000 -e lcd_present --gc-sections -o "$@" "$<"
prism-lcd-test: prism-lcd-fixture
	python3 -B phase4/test_lcd.py "$(PRISM_V9_OUT)" "$(ROM)" "$(PRISM_LCD_DIR)/lcd-test.elf"
	python3 -B phase4/test_present.py "$(PRISM_V9_OUT)" "$(ROM)" "$(PRISM_LCD_DIR)/lcd-present.elf"

PRISM_V30_OUT ?= $(CURDIR)/build/prism-v30
.PHONY: prism-v30 prism-v30-validate prism-v30-test
prism-v30:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v30.py "$(PRISM_V30_OUT)" "$(ROM)"
prism-v30-validate:
	python3 -B phase4/verify_v30.py "$(PRISM_V30_OUT)" "$(ROM)"
prism-v30-test:
	python3 -B phase4/test_v30.py "$(PRISM_V30_OUT)" "$(ROM)"
	python3 -B phase4/test_early_owner.py "$(PRISM_V30_OUT)" "$(ROM)"
	python3 -B phase4/test_first_owner.py "$(PRISM_V30_OUT)" "$(ROM)"
	python3 -B phase4/test_inline_owner.py "$(PRISM_V30_OUT)" "$(ROM)"
	python3 -B phase4/test_publication_limits.py "$(PRISM_V30_OUT)" "$(ROM)"
	python3 -B phase4/test_first_transfer.py "$(PRISM_V30_OUT)" "$(ROM)"
	python3 -B phase4/test_restored_dispatch.py "$(PRISM_V30_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_stream.py "$(PRISM_V30_OUT)" "$(ROM)"

PRISM_V31_OUT ?= $(CURDIR)/build/prism-v31
.PHONY: prism-v31 prism-v31-validate prism-v31-test
prism-v31:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v31.py "$(PRISM_V31_OUT)" "$(ROM)"
prism-v31-validate:
	python3 -B phase4/verify_v31.py "$(PRISM_V31_OUT)" "$(ROM)"
prism-v31-test:
	python3 -B phase4/test_v31.py "$(PRISM_V31_OUT)" "$(ROM)"
	python3 -B phase4/test_gui_delivery.py "$(PRISM_V31_OUT)" "$(ROM)"
	python3 -B phase4/test_gui_kernel.py "$(PRISM_V31_OUT)" "$(ROM)"
	python3 -B phase4/test_gui_poll.py "$(PRISM_V31_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_order.py "$(PRISM_V31_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_factory.py "$(PRISM_V31_OUT)" "$(ROM)"
	python3 -B phase4/test_gui_slots.py "$(PRISM_V31_OUT)" "$(ROM)"

PRISM_V32_OUT ?= $(CURDIR)/build/prism-v32
.PHONY: prism-v32 prism-v32-validate prism-v32-test
prism-v32:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v32.py "$(PRISM_V32_OUT)" "$(ROM)"
prism-v32-validate:
	python3 -B phase4/verify_v32.py "$(PRISM_V32_OUT)" "$(ROM)"
prism-v32-test:
	python3 -B phase4/test_v32.py "$(PRISM_V32_OUT)" "$(ROM)"
	python3 -B phase4/test_manager_completion.py "$(PRISM_V32_OUT)" "$(ROM)"
	python3 -B phase4/test_manager_power.py "$(PRISM_V32_OUT)" "$(ROM)"
	python3 -B phase4/test_manager_passive.py "$(PRISM_V32_OUT)" "$(ROM)"
	python3 -B phase4/test_manager_stock.py "$(PRISM_V32_OUT)" "$(ROM)"

PRISM_V33_OUT ?= $(CURDIR)/build/prism-v33
.PHONY: prism-v33 prism-v33-validate prism-v33-test
prism-v33:
	GMAKE="$(MAKE_COMMAND)" python3 -B phase4/build_v33.py "$(PRISM_V33_OUT)" "$(ROM)"
prism-v33-validate:
	python3 -B phase4/verify_v33.py "$(PRISM_V33_OUT)" "$(ROM)"
prism-v33-test:
	python3 -B phase4/test_v33.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_controller_queue.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_controller_sender.py "$(PRISM_V33_OUT)" "$(ROM)"

# V34 is a host-only investigation against the pinned V33 package.
.PHONY: prism-v34-test
prism-v34-test:
	python3 -B phase4/test_startup_heap.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_assert.py "$(PRISM_V33_OUT)" "$(ROM)"

# V35 advances both V34 boundaries without rebuilding the camera package.
.PHONY: prism-v35-test
prism-v35-test:
	python3 -B phase4/test_startup_queue.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_overlap.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_suspend.py "$(PRISM_V33_OUT)" "$(ROM)"

# V36 uses the same V33 application for serial delivery and recovery.
.PHONY: prism-v36-test
prism-v36-test:
	python3 -B phase4/test_startup_serial.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V37 reuses the verified V33 package in two offline replays.
.PHONY: prism-v37-test
prism-v37-test:
	python3 -B phase4/test_startup_sources.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_reset.py "$(PRISM_V33_OUT)" "$(ROM)"

# V38 checks resource scheduling and clock progress on the same package.
.PHONY: prism-v38-test
prism-v38-test:
	python3 -B phase4/test_startup_worker.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_supervision.py "$(PRISM_V33_OUT)" "$(ROM)"

# V39 runs the resource worker and independent traffic checks on V33.
.PHONY: prism-v39-test
prism-v39-test:
	python3 -B phase4/test_startup_resource.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_reentry.py "$(PRISM_V33_OUT)" "$(ROM)"

# V40 follows the ring request, receive interrupts and transfer completion.
.PHONY: prism-v40-test
prism-v40-test:
	python3 -B phase4/test_startup_request.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_transfer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V41 checks isolated resource notifications and the installed receiver.
.PHONY: prism-v41-test
prism-v41-test:
	python3 -B phase4/test_startup_inventory.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_notification.py "$(PRISM_V33_OUT)" "$(ROM)"

# V42 compares ring completion and queued slot activity on V33.
.PHONY: prism-v42-test
prism-v42-test:
	python3 -B phase4/test_startup_sampling.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_triggers.py "$(PRISM_V33_OUT)" "$(ROM)"

# V43 traces storage calculations and stage-one callback ownership on V33.
.PHONY: prism-v43-test
prism-v43-test:
	python3 -B phase4/test_startup_calculation.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_stage_owner.py "$(PRISM_V33_OUT)" "$(ROM)"

# V44 follows the file and property workers and stage-two callbacks on V33.
.PHONY: prism-v44-test
prism-v44-test:
	python3 -B phase4/test_startup_clients.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_barrier.py "$(PRISM_V33_OUT)" "$(ROM)"

# V45 replays the property and file queues, defaults and drive events on V33.
.PHONY: prism-v45-test
prism-v45-test:
	python3 -B phase4/test_startup_tasks.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_defaults.py "$(PRISM_V33_OUT)" "$(ROM)"

# V46 follows task activation, stored defaults, corrections and card events.
.PHONY: prism-v46-test
prism-v46-test:
	python3 -B phase4/test_startup_traffic.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_lookup.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_drives.py "$(PRISM_V33_OUT)" "$(ROM)"

# V47 selects a property record and checks drive presence and scheduling.
.PHONY: prism-v47-test
prism-v47-test:
	python3 -B phase4/test_startup_selection.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_presence.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V48 checks incoming records, dual-drive completion and registration waits.
.PHONY: prism-v48-test
prism-v48-test:
	python3 -B phase4/test_startup_incoming.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_dual.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_registration.py "$(PRISM_V33_OUT)" "$(ROM)"

# V49 checks local sends, device polling, worker traffic and completion ownership.
.PHONY: prism-v49-test
prism-v49-test:
	python3 -B phase4/test_startup_producer.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_notice.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_poll.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_volume.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_later.py "$(PRISM_V33_OUT)" "$(ROM)"

# V50 follows the deadline and delivery of subscribed properties.
.PHONY: prism-v50-test
prism-v50-test:
	python3 -B phase4/test_startup_deadline.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_owners.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_fields.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_deferred.py "$(PRISM_V33_OUT)" "$(ROM)"

# V51 compares timer ordering, device waits, diagnostic delivery and drive changes.
.PHONY: prism-v51-test
prism-v51-test:
	python3 -B phase4/test_startup_clocked.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_device_wait.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_report.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_changes.py "$(PRISM_V33_OUT)" "$(ROM)"

# V52 follows the transfer task, three timers, local abort output and drive flags.
.PHONY: prism-v52-test
prism-v52-test:
	python3 -B phase4/test_startup_fpga.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_timeline.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_abort.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_media.py "$(PRISM_V33_OUT)" "$(ROM)"

# V53 follows timed device requests, the first follow-up sample and drive replies.
.PHONY: prism-v53-test
prism-v53-test:
	python3 -B phase4/test_startup_pipeline.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_followup.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_replies.py "$(PRISM_V33_OUT)" "$(ROM)"

# V54 follows the 512 samples, alignment checks and pending requests.
.PHONY: prism-v54-test
prism-v54-test:
	python3 -B phase4/test_startup_sweep.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_drain.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_sample_status.py "$(PRISM_V33_OUT)" "$(ROM)"

# V55 follows repeated samples, error clearing and short and row queues.
.PHONY: prism-v55-test
prism-v55-test:
	python3 -B phase4/test_startup_marker.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_clear.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_scheduling.py "$(PRISM_V33_OUT)" "$(ROM)"

# V56 follows sector returns, drive retries, repeat sampling and marker reset.
.PHONY: prism-v56-test
prism-v56-test:
	python3 -B phase4/test_startup_decisions.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_drive_retry.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_marker_reset.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_resample.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_sector.py "$(PRISM_V33_OUT)" "$(ROM)"

# V57 checks sector recovery, read counts, re-entry, FileMgr and idle service.
.PHONY: prism-v57-test
prism-v57-test:
	python3 -B phase4/test_startup_sector_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_counts.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_reopen.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_read_event.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_activity.py "$(PRISM_V33_OUT)" "$(ROM)"

# V58 checks sample requests, drive reuse, wake-up and sector contents.
.PHONY: prism-v58-test
prism-v58-test:
	python3 -B phase4/test_startup_reuse.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_natural.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_guard_order.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_tuning.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_wake_idle.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_freshness.py "$(PRISM_V33_OUT)" "$(ROM)"

# V59 checks startup scheduling, drive enable, activity release and sector consumers.
.PHONY: prism-v59-test
prism-v59-test:
	python3 -B phase4/test_startup_drive_enable.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_consumer.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_pair_data.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_release.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_concurrent.py "$(PRISM_V33_OUT)" "$(ROM)"

# V60 checks duplicate task creation, handler installation and controller timing.
.PHONY: prism-v60-test
prism-v60-test:
	python3 -B phase4/test_startup_vectors.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_workers.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_cadence.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_outstanding.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_drive_activity.py "$(PRISM_V33_OUT)" "$(ROM)"

# V61 checks drive notifications, controller waits and both DMA workers.
.PHONY: prism-v61-test
prism-v61-test:
	python3 -B phase4/test_startup_delivery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_forwarded.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_queued_report.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_waiter.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_file_resume.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_worker_events.py "$(PRISM_V33_OUT)" "$(ROM)"

# V62 checks property queue timing, controller completions and FileMgr resumption.
.PHONY: prism-v62-test
prism-v62-test:
	python3 -B phase4/test_startup_power_change.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_property_queues.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_next_wait.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_resume_control.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_later_tuning.py "$(PRISM_V33_OUT)" "$(ROM)"

# V63 checks grouped and direct drive reports, serial output, resumed sampling and event signals.
.PHONY: prism-v63-test
prism-v63-test:
	python3 -B phase4/test_startup_publish_drive.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_drive_serial.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_resumed_setup.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_paired_signal.py "$(PRISM_V33_OUT)" "$(ROM)"

# V64 checks grouped reports, serial order, sample contents and USB driver signals.
.PHONY: prism-v64-test
prism-v64-test:
	python3 -B phase4/test_startup_whole_report.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_report_order.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_sample_input.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_signal_callers.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_mode_source.py "$(PRISM_V33_OUT)" "$(ROM)"

# V65 checks USB status, completion timing, cleanup and callback delivery.
.PHONY: prism-v65-test
prism-v65-test:
	python3 -B phase4/test_startup_usb_status.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_exchange.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_pending.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_close.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_callback.py "$(PRISM_V33_OUT)" "$(ROM)"

# V66 checks callback decisions, paired manager delivery and late completion.
.PHONY: prism-v66-test
prism-v66-test:
	python3 -B phase4/test_startup_usb_decision.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_reply.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_session.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_channels.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_late.py "$(PRISM_V33_OUT)" "$(ROM)"

# V67 selector registration and reply matching
.PHONY: prism-v67-test
prism-v67-test:
	python3 -B phase4/test_startup_usb_routes.py "$(PRISM_V33_OUT)" "$(ROM)"

# V68 callback gates and output state
.PHONY: prism-v68-test
prism-v68-test:
	python3 -B phase4/test_startup_usb_forwarding.py "$(PRISM_V33_OUT)" "$(ROM)"

# V69 USB completion reuse and mode selection
.PHONY: prism-v69-test
prism-v69-test:
	python3 -B phase4/test_startup_usb_reuse_completion.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_usb_fresh.py "$(PRISM_V33_OUT)" "$(ROM)"

# V70 property producers and independent resumption
.PHONY: prism-v70-test
prism-v70-test:
	python3 -B phase4/test_startup_usb_recovery_checks.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_usb_direct_listener.py "$(PRISM_V33_OUT)" "$(ROM)"

# V71 channel record ownership and initial delivery
.PHONY: prism-v71-test
prism-v71-test:
	python3 -B phase4/test_startup_usb_record_owners.py "$(PRISM_V33_OUT)" "$(ROM)"

# V72 queued property delivery and acknowledgment
.PHONY: prism-v72-test
prism-v72-test:
	python3 -B phase4/test_startup_usb_property_delivery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V73 Ceres request and completion timing
.PHONY: prism-v73-test
prism-v73-test:
	python3 -B phase4/test_startup_usb_ceres_job.py "$(PRISM_V33_OUT)" "$(ROM)"

# V74 channel delivery during a USB wait
.PHONY: prism-v74-test
prism-v74-test:
	python3 -B phase4/test_startup_usb_channel_schedule.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_address_views.py "$(PRISM_V33_OUT)" "$(ROM)"

# V75 nested USB register waits
.PHONY: prism-v75-test
prism-v75-test:
	python3 -B phase4/test_startup_usb_access_budget.py "$(PRISM_V33_OUT)" "$(ROM)"

# V76 USB transfers through the controller worker
.PHONY: prism-v76-test
prism-v76-test:
	python3 -B phase4/test_startup_usb_bus_worker.py "$(PRISM_V33_OUT)" "$(ROM)"

# V77 USB deadlines during successful transfers
.PHONY: prism-v77-test
prism-v77-test:
	python3 -B phase4/test_startup_usb_nested_deadline.py "$(PRISM_V33_OUT)" "$(ROM)"

# V78 diagnostic queue progress and camera readiness
.PHONY: prism-v78-test
prism-v78-test:
	python3 -B phase4/test_startup_usb_recovery_review.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_diagnostic_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V79 USB flag readers and writebacks
.PHONY: prism-v79-test
prism-v79-test:
	python3 -B phase4/test_startup_usb_flag_owners.py "$(PRISM_V33_OUT)" "$(ROM)"

# V80 USB scan and interrupt timing
.PHONY: prism-v80-test
prism-v80-test:
	python3 -B phase4/test_startup_usb_flag_timing.py "$(PRISM_V33_OUT)" "$(ROM)"

# V81 diagnostic processing after the sleep request
.PHONY: prism-v81-test
prism-v81-test:
	python3 -B phase4/test_startup_usb_diagnostic_sleep.py "$(PRISM_V33_OUT)" "$(ROM)"

# V82 diagnostic wake and USB recovery
.PHONY: prism-v82-test
prism-v82-test:
	python3 -B phase4/test_startup_usb_recovery_handoff.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_setup_budget.py "$(PRISM_V33_OUT)" "$(ROM)"

# V83 USB setup wait batches
.PHONY: prism-v83-test
prism-v83-test:
	python3 -B phase4/test_startup_usb_setup_poll.py "$(PRISM_V33_OUT)" "$(ROM)"

# V84 USB transmit readiness and block waits
.PHONY: prism-v84-test
prism-v84-test:
	python3 -B phase4/test_startup_usb_setup_send.py "$(PRISM_V33_OUT)" "$(ROM)"

# V85 USB receive limits and reply stride
.PHONY: prism-v85-test
prism-v85-test:
	python3 -B phase4/test_startup_usb_setup_receive.py "$(PRISM_V33_OUT)" "$(ROM)"

# V86 USB setup transfer results and final status
.PHONY: prism-v86-test
prism-v86-test:
	python3 -B phase4/test_startup_usb_setup_chain.py "$(PRISM_V33_OUT)" "$(ROM)"

# V87 USB block queues and callback waits
.PHONY: prism-v87-test
prism-v87-test:
	python3 -B phase4/test_startup_usb_setup_blocks.py "$(PRISM_V33_OUT)" "$(ROM)"

# V88 USB flag samples and controller history
.PHONY: prism-v88-test
prism-v88-test:
	python3 -B phase4/test_startup_usb_setup_sources.py "$(PRISM_V33_OUT)" "$(ROM)"

# V89 USB setup sleep totals across two channel waits
.PHONY: prism-v89-test
prism-v89-test:
	python3 -B phase4/test_startup_usb_setup_deadline.py "$(PRISM_V33_OUT)" "$(ROM)"

# V90 USB setup deadlines and independent wake checks
.PHONY: prism-v90-test
prism-v90-test:
	python3 -B phase4/test_startup_usb_setup_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_setup_inputs.py "$(PRISM_V33_OUT)" "$(ROM)"

# V91 immediate USB caller dispatch
.PHONY: prism-v91-test
prism-v91-test:
	python3 -B phase4/test_startup_usb_immediate.py "$(PRISM_V33_OUT)" "$(ROM)"

# V92 USB input registration and startup event
.PHONY: prism-v92-test
prism-v92-test:
	python3 -B phase4/test_startup_usb_line_selection.py "$(PRISM_V33_OUT)" "$(ROM)"

# V93 USB status samples at the retry limits
.PHONY: prism-v93-test
prism-v93-test:
	python3 -B phase4/test_startup_usb_late_flags.py "$(PRISM_V33_OUT)" "$(ROM)"

# V94 USB return port sample timing
.PHONY: prism-v94-test
prism-v94-test:
	python3 -B phase4/test_startup_usb_flag_interleave.py "$(PRISM_V33_OUT)" "$(ROM)"

# V95 late controller interrupts and flag delivery
.PHONY: prism-v95-test
prism-v95-test:
	python3 -B phase4/test_startup_usb_delayed_reply.py "$(PRISM_V33_OUT)" "$(ROM)"

# V96 notification reply timing after a missed flag
.PHONY: prism-v96-test
prism-v96-test:
	python3 -B phase4/test_startup_usb_inflight.py "$(PRISM_V33_OUT)" "$(ROM)"

# V97 USB reply routing and local updates
.PHONY: prism-v97-test
prism-v97-test:
	python3 -B phase4/test_startup_usb_line_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V98 USB callback registration and cleanup
.PHONY: prism-v98-test
prism-v98-test:
	python3 -B phase4/test_startup_usb_resume_sources.py "$(PRISM_V33_OUT)" "$(ROM)"

# V99 USB client messages after a reply
.PHONY: prism-v99-test
prism-v99-test:
	python3 -B phase4/test_startup_usb_reschedule.py "$(PRISM_V33_OUT)" "$(ROM)"

# V100 Late USB completion and client waits
.PHONY: prism-v100-test
prism-v100-test:
	python3 -B phase4/test_startup_usb_cutover.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_client_wait.py "$(PRISM_V33_OUT)" "$(ROM)"

# V101 USB client startup object check
.PHONY: prism-v101-test
prism-v101-test:
	python3 -B phase4/test_startup_usb_client_gate.py "$(PRISM_V33_OUT)" "$(ROM)"

# V102 USB client object publication
.PHONY: prism-v102-test
prism-v102-test:
	python3 -B phase4/test_startup_usb_client_open.py "$(PRISM_V33_OUT)" "$(ROM)"

# V103 USB enable wait before commands 26 and 27
.PHONY: prism-v103-test
prism-v103-test:
	python3 -B phase4/test_startup_usb_client_start.py "$(PRISM_V33_OUT)" "$(ROM)"

# V104 Initial USB client packets from both drivers
.PHONY: prism-v104-test
prism-v104-test:
	python3 -B phase4/test_startup_usb_client_queue.py "$(PRISM_V33_OUT)" "$(ROM)"

# V105 USB setup status and the open callback
.PHONY: prism-v105-test
prism-v105-test:
	python3 -B phase4/test_startup_usb_client_source.py "$(PRISM_V33_OUT)" "$(ROM)"

# V106 Cold USB registration from initialized data
.PHONY: prism-v106-test
prism-v106-test:
	python3 -B phase4/test_startup_usb_client_switch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V107 USB command 26 and client status timing
.PHONY: prism-v107-test
prism-v107-test:
	python3 -B phase4/test_startup_usb_driver_cycle.py "$(PRISM_V33_OUT)" "$(ROM)"

# V108 USB command 27 and the client close request
.PHONY: prism-v108-test
prism-v108-test:
	python3 -B phase4/test_startup_usb_driver_close.py "$(PRISM_V33_OUT)" "$(ROM)"

# V109 USB state delivery across a suspended caller
.PHONY: prism-v109-test
prism-v109-test:
	python3 -B phase4/test_startup_usb_client_sequence.py "$(PRISM_V33_OUT)" "$(ROM)"

# V110 USB completion reuse and startup recovery
.PHONY: prism-v110-test
prism-v110-test:
	python3 -B phase4/test_startup_usb_client_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_delayed_client.py "$(PRISM_V33_OUT)" "$(ROM)"

# V111 USB selector and mode releases
.PHONY: prism-v111-test
prism-v111-test:
	python3 -B phase4/test_startup_usb_selector_store.py "$(PRISM_V33_OUT)" "$(ROM)"

# V112 USB selector publication and cleanup
.PHONY: prism-v112-test
prism-v112-test:
	python3 -B phase4/test_startup_usb_selector_choice.py "$(PRISM_V33_OUT)" "$(ROM)"

# V113 USB client close and direct selector update
.PHONY: prism-v113-test
prism-v113-test:
	python3 -B phase4/test_startup_usb_selector_restore.py "$(PRISM_V33_OUT)" "$(ROM)"

# V114 USB callback teardown before reopen
.PHONY: prism-v114-test
prism-v114-test:
	python3 -B phase4/test_startup_usb_selector_client.py "$(PRISM_V33_OUT)" "$(ROM)"

# V115 USB driver retention across client reopen
.PHONY: prism-v115-test
prism-v115-test:
	python3 -B phase4/test_startup_usb_selector_switch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V116 USB enable after a failed post or wait
.PHONY: prism-v116-test
prism-v116-test:
	python3 -B phase4/test_startup_usb_enable_post.py "$(PRISM_V33_OUT)" "$(ROM)"

# V117 USB command 22 worker and completion
.PHONY: prism-v117-test
prism-v117-test:
	python3 -B phase4/test_startup_usb_enable_scan.py "$(PRISM_V33_OUT)" "$(ROM)"

# V118 USB notice order during command 22
.PHONY: prism-v118-test
prism-v118-test:
	python3 -B phase4/test_startup_usb_enable_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V119 USB reply timing at the enable return
.PHONY: prism-v119-test
prism-v119-test:
	python3 -B phase4/test_startup_usb_scan_reply.py "$(PRISM_V33_OUT)" "$(ROM)"

# V120 USB scan reply through command 27
.PHONY: prism-v120-test
prism-v120-test:
	python3 -B phase4/test_startup_usb_scan_consume.py "$(PRISM_V33_OUT)" "$(ROM)"

# V121 USB stop on the switch to selector 1
.PHONY: prism-v121-test
prism-v121-test:
	python3 -B phase4/test_startup_usb_client_close.py "$(PRISM_V33_OUT)" "$(ROM)"

# V122 USB alternate driver open source
.PHONY: prism-v122-test
prism-v122-test:
	python3 -B phase4/test_startup_usb_client_reopen.py "$(PRISM_V33_OUT)" "$(ROM)"

# V123 USB alternate callback and message selection
.PHONY: prism-v123-test
prism-v123-test:
	python3 -B phase4/test_startup_usb_client_sender.py "$(PRISM_V33_OUT)" "$(ROM)"

# V124 USB return request from command 26
.PHONY: prism-v124-test
prism-v124-test:
	python3 -B phase4/test_startup_usb_client_pending.py "$(PRISM_V33_OUT)" "$(ROM)"

# V125 USB selector round trip and second enable
.PHONY: prism-v125-test
prism-v125-test:
	python3 -B phase4/test_startup_usb_client_duplicate.py "$(PRISM_V33_OUT)" "$(ROM)"

# V126 USB command 22 completion after setup reuse
.PHONY: prism-v126-test
prism-v126-test:
	python3 -B phase4/test_startup_usb_enable_credit.py "$(PRISM_V33_OUT)" "$(ROM)"

# V127 USB notice with a pending enable signal
.PHONY: prism-v127-test
prism-v127-test:
	python3 -B phase4/test_startup_usb_enable_handoff.py "$(PRISM_V33_OUT)" "$(ROM)"

# V128 USB command 27 takes the enable signal
.PHONY: prism-v128-test
prism-v128-test:
	python3 -B phase4/test_startup_usb_enable_next.py "$(PRISM_V33_OUT)" "$(ROM)"

# V129 USB enable and wake while setup stays suspended
.PHONY: prism-v129-test
prism-v129-test:
	python3 -B phase4/test_startup_usb_enable_idle.py "$(PRISM_V33_OUT)" "$(ROM)"

# V130 USB selector and independent recovery
.PHONY: prism-v130-test
prism-v130-test:
	python3 -B phase4/test_startup_usb_enable_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V131 Alternate USB state edges
.PHONY: prism-v131-test
prism-v131-test:
	python3 -B phase4/test_startup_usb_alt_table.py "$(PRISM_V33_OUT)" "$(ROM)"

# V132 Alternate USB table registration
.PHONY: prism-v132-test
prism-v132-test:
	python3 -B phase4/test_startup_usb_alt_route.py "$(PRISM_V33_OUT)" "$(ROM)"

# V133 Alternate USB packet routing
.PHONY: prism-v133-test
prism-v133-test:
	python3 -B phase4/test_startup_usb_alt_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V134 Alternate USB queue ownership
.PHONY: prism-v134-test
prism-v134-test:
	python3 -B phase4/test_startup_usb_alt_queue.py "$(PRISM_V33_OUT)" "$(ROM)"

# V135 Alternate USB interrupt event selection
.PHONY: prism-v135-test
prism-v135-test:
	python3 -B phase4/test_startup_usb_alt_source.py "$(PRISM_V33_OUT)" "$(ROM)"

# V136 Alternate USB interrupt masking
.PHONY: prism-v136-test
prism-v136-test:
	python3 -B phase4/test_startup_usb_alt_mask.py "$(PRISM_V33_OUT)" "$(ROM)"

# V137 Alternate USB worker delivery
.PHONY: prism-v137-test
prism-v137-test:
	python3 -B phase4/test_startup_usb_alt_pending.py "$(PRISM_V33_OUT)" "$(ROM)"

# V138 Alternate USB state machine delivery
.PHONY: prism-v138-test
prism-v138-test:
	python3 -B phase4/test_startup_usb_alt_clear.py "$(PRISM_V33_OUT)" "$(ROM)"

# V139 Alternate USB re-enable after dispatch
.PHONY: prism-v139-test
prism-v139-test:
	python3 -B phase4/test_startup_usb_alt_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V140 Alternate USB repeated delivery
.PHONY: prism-v140-test
prism-v140-test:
	python3 -B phase4/test_startup_usb_alt_replay.py "$(PRISM_V33_OUT)" "$(ROM)"

# V141 Duplicate USB open service ownership
.PHONY: prism-v141-test
prism-v141-test:
	python3 -B phase4/test_startup_usb_pair_open.py "$(PRISM_V33_OUT)" "$(ROM)"

# V142 Duplicate USB client close selection
.PHONY: prism-v142-test
prism-v142-test:
	python3 -B phase4/test_startup_usb_pair_close.py "$(PRISM_V33_OUT)" "$(ROM)"

# V143 USB close helper and published client
.PHONY: prism-v143-test
prism-v143-test:
	python3 -B phase4/test_startup_usb_pair_release.py "$(PRISM_V33_OUT)" "$(ROM)"

# V144 USB driver registration on duplicate open
.PHONY: prism-v144-test
prism-v144-test:
	python3 -B phase4/test_startup_usb_pair_handles.py "$(PRISM_V33_OUT)" "$(ROM)"

# V145 USB callback delivery after replacement
.PHONY: prism-v145-test
prism-v145-test:
	python3 -B phase4/test_startup_usb_pair_owner.py "$(PRISM_V33_OUT)" "$(ROM)"

# V146 USB callback rows during ordinary close
.PHONY: prism-v146-test
prism-v146-test:
	python3 -B phase4/test_startup_usb_pair_unregister.py "$(PRISM_V33_OUT)" "$(ROM)"

# V147 USB callback ownership across command 23
.PHONY: prism-v147-test
prism-v147-test:
	python3 -B phase4/test_startup_usb_pair_event.py "$(PRISM_V33_OUT)" "$(ROM)"

# V148 USB registration after a completed stop
.PHONY: prism-v148-test
prism-v148-test:
	python3 -B phase4/test_startup_usb_pair_restore.py "$(PRISM_V33_OUT)" "$(ROM)"

# V149 USB delayed client reuse
.PHONY: prism-v149-test
prism-v149-test:
	python3 -B phase4/test_startup_usb_pair_state.py "$(PRISM_V33_OUT)" "$(ROM)"

# V150 USB close before delayed reuse
.PHONY: prism-v150-test
prism-v150-test:
	python3 -B phase4/test_startup_usb_pair_cycle.py "$(PRISM_V33_OUT)" "$(ROM)"

# V151 USB stop and the pending command 27 signal
.PHONY: prism-v151-test
prism-v151-test:
	python3 -B phase4/test_startup_usb_stop_consumer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V152 USB worker completion after stop returns
.PHONY: prism-v152-test
prism-v152-test:
	python3 -B phase4/test_startup_usb_stop_queue.py "$(PRISM_V33_OUT)" "$(ROM)"

# V153 USB client stop from the posted close
.PHONY: prism-v153-test
prism-v153-test:
	python3 -B phase4/test_startup_usb_stop_worker.py "$(PRISM_V33_OUT)" "$(ROM)"

# V154 USB stop worker before the client wait
.PHONY: prism-v154-test
prism-v154-test:
	python3 -B phase4/test_startup_usb_stop_credit.py "$(PRISM_V33_OUT)" "$(ROM)"

# V155 USB stop rejection and repeat calls
.PHONY: prism-v155-test
prism-v155-test:
	python3 -B phase4/test_startup_usb_stop_event.py "$(PRISM_V33_OUT)" "$(ROM)"

# V156 USB client state at the stop diagnostic
.PHONY: prism-v156-test
prism-v156-test:
	python3 -B phase4/test_startup_usb_stop_wait.py "$(PRISM_V33_OUT)" "$(ROM)"

# V157 USB alternate selection after a stop report
.PHONY: prism-v157-test
prism-v157-test:
	python3 -B phase4/test_startup_usb_stop_timer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V158 USB stop with the setup caller suspended
.PHONY: prism-v158-test
prism-v158-test:
	python3 -B phase4/test_startup_usb_stop_resume.py "$(PRISM_V33_OUT)" "$(ROM)"

# V159 USB reactivation before setup resumes
.PHONY: prism-v159-test
prism-v159-test:
	python3 -B phase4/test_startup_usb_stop_repeat.py "$(PRISM_V33_OUT)" "$(ROM)"

# V160 USB client stop before setup resumes
.PHONY: prism-v160-test
prism-v160-test:
	python3 -B phase4/test_startup_usb_stop_review.py "$(PRISM_V33_OUT)" "$(ROM)"

# V161 Cold USB callback order
.PHONY: prism-v161-test
prism-v161-test:
	python3 -B phase4/test_startup_usb_boot_fields.py "$(PRISM_V33_OUT)" "$(ROM)"

# V162 Startup event after cold USB registration
.PHONY: prism-v162-test
prism-v162-test:
	python3 -B phase4/test_startup_usb_boot_event.py "$(PRISM_V33_OUT)" "$(ROM)"

# V163 Repeated startup with a retained selector
.PHONY: prism-v163-test
prism-v163-test:
	python3 -B phase4/test_startup_usb_boot_repeat.py "$(PRISM_V33_OUT)" "$(ROM)"

# V164 USB status readback and selection gate
.PHONY: prism-v164-test
prism-v164-test:
	python3 -B phase4/test_startup_usb_boot_gate.py "$(PRISM_V33_OUT)" "$(ROM)"

# V165 Repeated USB startup at stage four
.PHONY: prism-v165-test
prism-v165-test:
	python3 -B phase4/test_startup_usb_boot_delivery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V166 File and USB event ordering
.PHONY: prism-v166-test
prism-v166-test:
	python3 -B phase4/test_startup_usb_boot_late.py "$(PRISM_V33_OUT)" "$(ROM)"

# V167 Stage completion after a rejected post
.PHONY: prism-v167-test
prism-v167-test:
	python3 -B phase4/test_startup_usb_boot_publish.py "$(PRISM_V33_OUT)" "$(ROM)"

# V168 Stage four dispatch after USB registration
.PHONY: prism-v168-test
prism-v168-test:
	python3 -B phase4/test_startup_usb_boot_rechoose.py "$(PRISM_V33_OUT)" "$(ROM)"

# V169 Stage four callback preparation
.PHONY: prism-v169-test
prism-v169-test:
	python3 -B phase4/test_startup_usb_boot_retain.py "$(PRISM_V33_OUT)" "$(ROM)"

# V170 Stage five callback values
.PHONY: prism-v170-test
prism-v170-test:
	python3 -B phase4/test_startup_usb_boot_select.py "$(PRISM_V33_OUT)" "$(ROM)"

# V171 Final startup event order
.PHONY: prism-v171-test
prism-v171-test:
	python3 -B phase4/test_startup_usb_final_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V172 Final startup worker dispatch
.PHONY: prism-v172-test
prism-v172-test:
	python3 -B phase4/test_startup_usb_final_worker.py "$(PRISM_V33_OUT)" "$(ROM)"

# V173 Final startup sequence release
.PHONY: prism-v173-test
prism-v173-test:
	python3 -B phase4/test_startup_usb_final_release.py "$(PRISM_V33_OUT)" "$(ROM)"

# V174 Manager row selection
.PHONY: prism-v174-test
prism-v174-test:
	python3 -B phase4/test_startup_usb_source_action.py "$(PRISM_V33_OUT)" "$(ROM)"

# V175 Setup configuration filters
.PHONY: prism-v175-test
prism-v175-test:
	python3 -B phase4/test_startup_usb_source_filter.py "$(PRISM_V33_OUT)" "$(ROM)"

# V176 Manager row conditions
.PHONY: prism-v176-test
prism-v176-test:
	python3 -B phase4/test_startup_usb_source_deferral.py "$(PRISM_V33_OUT)" "$(ROM)"

# V177 Manager sample provider
.PHONY: prism-v177-test
prism-v177-test:
	python3 -B phase4/test_startup_usb_source_setting.py "$(PRISM_V33_OUT)" "$(ROM)"

# V178 Deferred setup with an unset configuration
.PHONY: prism-v178-test
prism-v178-test:
	python3 -B phase4/test_startup_usb_source_timer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V179 Setup transition request and reversal
.PHONY: prism-v179-test
prism-v179-test:
	python3 -B phase4/test_startup_usb_source_route.py "$(PRISM_V33_OUT)" "$(ROM)"

# V180 Setup preparation and timer ownership
.PHONY: prism-v180-test
prism-v180-test:
	python3 -B phase4/test_startup_usb_source_state.py "$(PRISM_V33_OUT)" "$(ROM)"

# V181 USB publication with an active driver
.PHONY: prism-v181-test
prism-v181-test:
	python3 -B phase4/test_startup_usb_source_driver.py "$(PRISM_V33_OUT)" "$(ROM)"

# V182 USB open before selector publication
.PHONY: prism-v182-test
prism-v182-test:
	python3 -B phase4/test_startup_usb_source_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V183 Client dispatch before driver release
.PHONY: prism-v183-test
prism-v183-test:
	python3 -B phase4/test_startup_usb_source_caller.py "$(PRISM_V33_OUT)" "$(ROM)"

# V184 Client dispatch after publication
.PHONY: prism-v184-test
prism-v184-test:
	python3 -B phase4/test_startup_usb_source_notify.py "$(PRISM_V33_OUT)" "$(ROM)"

# V185 Client dispatch between publication stores
.PHONY: prism-v185-test
prism-v185-test:
	python3 -B phase4/test_startup_usb_source_lock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V186 Client cleanup during suspended setup
.PHONY: prism-v186-test
prism-v186-test:
	python3 -B phase4/test_startup_usb_recovery_clean.py "$(PRISM_V33_OUT)" "$(ROM)"

# V187 Alternate selection during suspended setup
.PHONY: prism-v187-test
prism-v187-test:
	python3 -B phase4/test_startup_usb_recovery_switch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V188 Alternate open before setup resumes
.PHONY: prism-v188-test
prism-v188-test:
	python3 -B phase4/test_startup_usb_recovery_packet.py "$(PRISM_V33_OUT)" "$(ROM)"

# V189 Alternate driver construction
.PHONY: prism-v189-test
prism-v189-test:
	python3 -B phase4/test_startup_usb_recovery_open.py "$(PRISM_V33_OUT)" "$(ROM)"

# V190 Alternate client callback installation
.PHONY: prism-v190-test
prism-v190-test:
	python3 -B phase4/test_startup_usb_recovery_decision.py "$(PRISM_V33_OUT)" "$(ROM)"

# V191 Alternate callback delivery
.PHONY: prism-v191-test
prism-v191-test:
	python3 -B phase4/test_startup_usb_recovery_post.py "$(PRISM_V33_OUT)" "$(ROM)"

# V192 Alternate registrations at client release
.PHONY: prism-v192-test
prism-v192-test:
	python3 -B phase4/test_startup_usb_recovery_early.py "$(PRISM_V33_OUT)" "$(ROM)"

# V193 Second alternate client open
.PHONY: prism-v193-test
prism-v193-test:
	python3 -B phase4/test_startup_usb_recovery_drain.py "$(PRISM_V33_OUT)" "$(ROM)"

# V194 Alternate client enable during suspension
.PHONY: prism-v194-test
prism-v194-test:
	python3 -B phase4/test_startup_usb_recovery_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V195 Manager timer at the first timeout
.PHONY: prism-v195-test
prism-v195-test:
	python3 -B phase4/test_startup_usb_recovery_reopen.py "$(PRISM_V33_OUT)" "$(ROM)"

# V196 Manager timer at the second timeout
.PHONY: prism-v196-test
prism-v196-test:
	python3 -B phase4/test_startup_usb_recovery_repeat.py "$(PRISM_V33_OUT)" "$(ROM)"

# V197 Timer message delivery under queue pressure
.PHONY: prism-v197-test
prism-v197-test:
	python3 -B phase4/test_startup_usb_recovery_timer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V198 Manager state during the timer retry
.PHONY: prism-v198-test
prism-v198-test:
	python3 -B phase4/test_startup_usb_recovery_idle.py "$(PRISM_V33_OUT)" "$(ROM)"

# V199 USB selection and timer registration after resume
.PHONY: prism-v199-test
prism-v199-test:
	python3 -B phase4/test_startup_usb_resume_outcome.py "$(PRISM_V33_OUT)" "$(ROM)"

# V200 Cold manager priority
.PHONY: prism-v200-test
prism-v200-test:
	python3 -B phase4/test_startup_usb_manager_install.py "$(PRISM_V33_OUT)" "$(ROM)"

# V201 Manager queue and task creation
.PHONY: prism-v201-test
prism-v201-test:
	python3 -B phase4/test_startup_usb_manager_job.py "$(PRISM_V33_OUT)" "$(ROM)"

# V202 Manager storage before task creation
.PHONY: prism-v202-test
prism-v202-test:
	python3 -B phase4/test_startup_usb_manager_start.py "$(PRISM_V33_OUT)" "$(ROM)"

# V203 Worker creation cleanup
.PHONY: prism-v203-test
prism-v203-test:
	python3 -B phase4/test_startup_usb_manager_cleanup.py "$(PRISM_V33_OUT)" "$(ROM)"

# V204 Task priority forwarding
.PHONY: prism-v204-test
prism-v204-test:
	python3 -B phase4/test_startup_usb_manager_priority.py "$(PRISM_V33_OUT)" "$(ROM)"

# V205 Ready list tie breaking
.PHONY: prism-v205-test
prism-v205-test:
	python3 -B phase4/test_startup_usb_priority_ties.py "$(PRISM_V33_OUT)" "$(ROM)"

# V206 Client queue blocking
.PHONY: prism-v206-test
prism-v206-test:
	python3 -B phase4/test_startup_usb_priority_block.py "$(PRISM_V33_OUT)" "$(ROM)"

# V207 Client delivery and scheduling
.PHONY: prism-v207-test
prism-v207-test:
	python3 -B phase4/test_startup_usb_priority_wake.py "$(PRISM_V33_OUT)" "$(ROM)"

# V208 Manager callback with a blocked client
.PHONY: prism-v208-test
prism-v208-test:
	python3 -B phase4/test_startup_usb_priority_post.py "$(PRISM_V33_OUT)" "$(ROM)"

# V209 First receive after manager blocking
.PHONY: prism-v209-test
prism-v209-test:
	python3 -B phase4/test_startup_usb_priority_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V210 Cold closes before the waiting open
.PHONY: prism-v210-test
prism-v210-test:
	python3 -B phase4/test_startup_usb_priority_close.py "$(PRISM_V33_OUT)" "$(ROM)"

# V211 Command 22 after equal priority delivery
.PHONY: prism-v211-test
prism-v211-test:
	python3 -B phase4/test_startup_usb_priority_change.py "$(PRISM_V33_OUT)" "$(ROM)"

# V212 Higher priority client comparison
.PHONY: prism-v212-test
prism-v212-test:
	python3 -B phase4/test_startup_usb_priority_lock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V213 Equal priority rotation before release
.PHONY: prism-v213-test
prism-v213-test:
	python3 -B phase4/test_startup_usb_priority_window.py "$(PRISM_V33_OUT)" "$(ROM)"

# V214 Rotation after the selector store
.PHONY: prism-v214-test
prism-v214-test:
	python3 -B phase4/test_startup_usb_priority_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V215 Sixth packet on the alternate client stack
.PHONY: prism-v215-test
prism-v215-test:
	python3 -B phase4/test_startup_usb_sixth_decode.py "$(PRISM_V33_OUT)" "$(ROM)"

# V216 Callback owners during the sixth open
.PHONY: prism-v216-test
prism-v216-test:
	python3 -B phase4/test_startup_usb_sixth_select.py "$(PRISM_V33_OUT)" "$(ROM)"

# V217 Alternate shutdown before USB enable
.PHONY: prism-v217-test
prism-v217-test:
	python3 -B phase4/test_startup_usb_sixth_open.py "$(PRISM_V33_OUT)" "$(ROM)"

# V218 Close notification during USB handoff
.PHONY: prism-v218-test
prism-v218-test:
	python3 -B phase4/test_startup_usb_sixth_enable.py "$(PRISM_V33_OUT)" "$(ROM)"

# V219 Shared owner gate on alternate notification
.PHONY: prism-v219-test
prism-v219-test:
	python3 -B phase4/test_startup_usb_sixth_wait.py "$(PRISM_V33_OUT)" "$(ROM)"

# V220 Pending close across USB enable
.PHONY: prism-v220-test
prism-v220-test:
	python3 -B phase4/test_startup_usb_sixth_signal.py "$(PRISM_V33_OUT)" "$(ROM)"

# V221 Close from the inactive alternate level
.PHONY: prism-v221-test
prism-v221-test:
	python3 -B phase4/test_startup_usb_sixth_join.py "$(PRISM_V33_OUT)" "$(ROM)"

# V222 Stop order across two active drivers
.PHONY: prism-v222-test
prism-v222-test:
	python3 -B phase4/test_startup_usb_sixth_switch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V223 Client ownership at stop expiry
.PHONY: prism-v223-test
prism-v223-test:
	python3 -B phase4/test_startup_usb_sixth_owner.py "$(PRISM_V33_OUT)" "$(ROM)"

# V224 Client release after two stops
.PHONY: prism-v224-test
prism-v224-test:
	python3 -B phase4/test_startup_usb_sixth_event.py "$(PRISM_V33_OUT)" "$(ROM)"

# V225 Reopen after the stop report control
.PHONY: prism-v225-test
prism-v225-test:
	python3 -B phase4/test_startup_usb_sixth_release.py "$(PRISM_V33_OUT)" "$(ROM)"

# V226 Reuse during the USB handoff
.PHONY: prism-v226-test
prism-v226-test:
	python3 -B phase4/test_startup_usb_sixth_reuse.py "$(PRISM_V33_OUT)" "$(ROM)"

# V227 Generated close on the resumed client
.PHONY: prism-v227-test
prism-v227-test:
	python3 -B phase4/test_startup_usb_sixth_close.py "$(PRISM_V33_OUT)" "$(ROM)"

# V228 Seventh packet stop and completion
.PHONY: prism-v228-test
prism-v228-test:
	python3 -B phase4/test_startup_usb_sixth_stop.py "$(PRISM_V33_OUT)" "$(ROM)"

# V229 End of the seven packet sequence
.PHONY: prism-v229-test
prism-v229-test:
	python3 -B phase4/test_startup_usb_sixth_cleanup.py "$(PRISM_V33_OUT)" "$(ROM)"

# V230 Requests to rotate the ready list
.PHONY: prism-v230-test
prism-v230-test:
	python3 -B phase4/test_startup_usb_tick_switch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V231 Nested dispatch holds
.PHONY: prism-v231-test
prism-v231-test:
	python3 -B phase4/test_startup_usb_tick_ready.py "$(PRISM_V33_OUT)" "$(ROM)"

# V232 Interrupt return with two tasks ready
.PHONY: prism-v232-test
prism-v232-test:
	python3 -B phase4/test_startup_usb_tick_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V233 Clock service with an empty timer list
.PHONY: prism-v233-test
prism-v233-test:
	python3 -B phase4/test_startup_usb_tick_slice.py "$(PRISM_V33_OUT)" "$(ROM)"

# V234 Zero delay and one millisecond sleep
.PHONY: prism-v234-test
prism-v234-test:
	python3 -B phase4/test_startup_usb_tick_rotate.py "$(PRISM_V33_OUT)" "$(ROM)"

# V235 Manager wake at the sleep deadline
.PHONY: prism-v235-test
prism-v235-test:
	python3 -B phase4/test_startup_usb_tick_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V236 Return after the client blocks
.PHONY: prism-v236-test
prism-v236-test:
	python3 -B phase4/test_startup_usb_tick_client.py "$(PRISM_V33_OUT)" "$(ROM)"

# V237 Driver lock release without a waiter
.PHONY: prism-v237-test
prism-v237-test:
	python3 -B phase4/test_startup_usb_tick_late.py "$(PRISM_V33_OUT)" "$(ROM)"

# V238 Order after waking a lock waiter
.PHONY: prism-v238-test
prism-v238-test:
	python3 -B phase4/test_startup_usb_tick_delay.py "$(PRISM_V33_OUT)" "$(ROM)"

# V239 Higher priority lock waiter
.PHONY: prism-v239-test
prism-v239-test:
	python3 -B phase4/test_startup_usb_tick_setup.py "$(PRISM_V33_OUT)" "$(ROM)"

# V240 Return from lock preemption
.PHONY: prism-v240-test
prism-v240-test:
	python3 -B phase4/test_startup_usb_tick_close.py "$(PRISM_V33_OUT)" "$(ROM)"

# V241 Two takes in the cold open
.PHONY: prism-v241-test
prism-v241-test:
	python3 -B phase4/test_startup_usb_gate_wait.py "$(PRISM_V33_OUT)" "$(ROM)"

# V242 Command 24 without an available signal
.PHONY: prism-v242-test
prism-v242-test:
	python3 -B phase4/test_startup_usb_gate_timer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V243 Command 24 on the driver queue
.PHONY: prism-v243-test
prism-v243-test:
	python3 -B phase4/test_startup_usb_gate_queue.py "$(PRISM_V33_OUT)" "$(ROM)"

# V244 Completion before driver lock release
.PHONY: prism-v244-test
prism-v244-test:
	python3 -B phase4/test_startup_usb_gate_wake.py "$(PRISM_V33_OUT)" "$(ROM)"

# V245 Timer cleanup at the wait return
.PHONY: prism-v245-test
prism-v245-test:
	python3 -B phase4/test_startup_usb_gate_ready.py "$(PRISM_V33_OUT)" "$(ROM)"

# V246 Second lock release in the manager
.PHONY: prism-v246-test
prism-v246-test:
	python3 -B phase4/test_startup_usb_gate_route.py "$(PRISM_V33_OUT)" "$(ROM)"

# V247 Completion before the timer callback
.PHONY: prism-v247-test
prism-v247-test:
	python3 -B phase4/test_startup_usb_gate_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V248 Timer callback before completion
.PHONY: prism-v248-test
prism-v248-test:
	python3 -B phase4/test_startup_usb_gate_replay.py "$(PRISM_V33_OUT)" "$(ROM)"

# V249 Suspension after the late completion
.PHONY: prism-v249-test
prism-v249-test:
	python3 -B phase4/test_startup_usb_gate_release.py "$(PRISM_V33_OUT)" "$(ROM)"

# V250 Which completion enabled the client
.PHONY: prism-v250-test
prism-v250-test:
	python3 -B phase4/test_startup_usb_gate_review.py "$(PRISM_V33_OUT)" "$(ROM)"

# V251 Command 22 after early enable
.PHONY: prism-v251-test
prism-v251-test:
	python3 -B phase4/test_startup_usb_handoff_decode.py "$(PRISM_V33_OUT)" "$(ROM)"

# V252 Driver setup before the register scan
.PHONY: prism-v252-test
prism-v252-test:
	python3 -B phase4/test_startup_usb_handoff_work.py "$(PRISM_V33_OUT)" "$(ROM)"

# V253 Which scan sample queues command 21
.PHONY: prism-v253-test
prism-v253-test:
	python3 -B phase4/test_startup_usb_handoff_callback.py "$(PRISM_V33_OUT)" "$(ROM)"

# V254 Registration before command 22 completion
.PHONY: prism-v254-test
prism-v254-test:
	python3 -B phase4/test_startup_usb_handoff_enable.py "$(PRISM_V33_OUT)" "$(ROM)"

# V255 Command 22 completion ownership
.PHONY: prism-v255-test
prism-v255-test:
	python3 -B phase4/test_startup_usb_handoff_release.py "$(PRISM_V33_OUT)" "$(ROM)"

# V256 Three empty receives
.PHONY: prism-v256-test
prism-v256-test:
	python3 -B phase4/test_startup_usb_handoff_receive.py "$(PRISM_V33_OUT)" "$(ROM)"

# V257 Reply cleared before dispatch
.PHONY: prism-v257-test
prism-v257-test:
	python3 -B phase4/test_startup_usb_handoff_next.py "$(PRISM_V33_OUT)" "$(ROM)"

# V258 Inactive input during reply handling
.PHONY: prism-v258-test
prism-v258-test:
	python3 -B phase4/test_startup_usb_handoff_post.py "$(PRISM_V33_OUT)" "$(ROM)"

# V259 Reply acknowledgement and driver completion
.PHONY: prism-v259-test
prism-v259-test:
	python3 -B phase4/test_startup_usb_handoff_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V260 Delayed reply through the worker poll
.PHONY: prism-v260-test
prism-v260-test:
	python3 -B phase4/test_startup_usb_handoff_event.py "$(PRISM_V33_OUT)" "$(ROM)"

# V261 Status storage for reply kind 12
.PHONY: prism-v261-test
prism-v261-test:
	python3 -B phase4/test_startup_usb_handoff_queued.py "$(PRISM_V33_OUT)" "$(ROM)"

# V262 Client fields cleared by reply kind 13
.PHONY: prism-v262-test
prism-v262-test:
	python3 -B phase4/test_startup_usb_handoff_stop.py "$(PRISM_V33_OUT)" "$(ROM)"

# V263 Packet selection for reply kind 1
.PHONY: prism-v263-test
prism-v263-test:
	python3 -B phase4/test_startup_usb_handoff_reply.py "$(PRISM_V33_OUT)" "$(ROM)"

# V264 Packet 10 delivery from the worker
.PHONY: prism-v264-test
prism-v264-test:
	python3 -B phase4/test_startup_usb_handoff_empty.py "$(PRISM_V33_OUT)" "$(ROM)"

# V265 Client dispatch of packet 10
.PHONY: prism-v265-test
prism-v265-test:
	python3 -B phase4/test_startup_usb_handoff_timing.py "$(PRISM_V33_OUT)" "$(ROM)"

# V266 Command selected by packet 10
.PHONY: prism-v266-test
prism-v266-test:
	python3 -B phase4/test_startup_usb_handoff_expiry.py "$(PRISM_V33_OUT)" "$(ROM)"

# V267 Command 27 consumes the prior completion
.PHONY: prism-v267-test
prism-v267-test:
	python3 -B phase4/test_startup_usb_handoff_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V268 Client close before driver dispatch
.PHONY: prism-v268-test
prism-v268-test:
	python3 -B phase4/test_startup_usb_handoff_record.py "$(PRISM_V33_OUT)" "$(ROM)"

# V269 Stop queued behind command 27
.PHONY: prism-v269-test
prism-v269-test:
	python3 -B phase4/test_startup_usb_handoff_close.py "$(PRISM_V33_OUT)" "$(ROM)"

# V270 Worker selected by the stop wait
.PHONY: prism-v270-test
prism-v270-test:
	python3 -B phase4/test_startup_usb_handoff_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V271 Command 27 wakes the stop waiter
.PHONY: prism-v271-test
prism-v271-test:
	python3 -B phase4/test_startup_usb_natural_start.py "$(PRISM_V33_OUT)" "$(ROM)"

# V272 Inactive and delayed command 27 inputs
.PHONY: prism-v272-test
prism-v272-test:
	python3 -B phase4/test_startup_usb_natural_lock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V273 Stop dispatch after the client wake
.PHONY: prism-v273-test
prism-v273-test:
	python3 -B phase4/test_startup_usb_natural_ready.py "$(PRISM_V33_OUT)" "$(ROM)"

# V274 The stop signal arrives second
.PHONY: prism-v274-test
prism-v274-test:
	python3 -B phase4/test_startup_usb_natural_timer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V275 Stop return with one spare signal
.PHONY: prism-v275-test
prism-v275-test:
	python3 -B phase4/test_startup_usb_natural_manager.py "$(PRISM_V33_OUT)" "$(ROM)"

# V276 USB retirement before alternate selection
.PHONY: prism-v276-test
prism-v276-test:
	python3 -B phase4/test_startup_usb_natural_delay.py "$(PRISM_V33_OUT)" "$(ROM)"

# V277 The alternate selector takes effect
.PHONY: prism-v277-test
prism-v277-test:
	python3 -B phase4/test_startup_usb_natural_pick.py "$(PRISM_V33_OUT)" "$(ROM)"

# V278 Alternate open before progress publication
.PHONY: prism-v278-test
prism-v278-test:
	python3 -B phase4/test_startup_usb_natural_callback.py "$(PRISM_V33_OUT)" "$(ROM)"

# V279 Next open on the original client stack
.PHONY: prism-v279-test
prism-v279-test:
	python3 -B phase4/test_startup_usb_natural_event.py "$(PRISM_V33_OUT)" "$(ROM)"

# V280 Alternate enable and the USB completion
.PHONY: prism-v280-test
prism-v280-test:
	python3 -B phase4/test_startup_usb_natural_route.py "$(PRISM_V33_OUT)" "$(ROM)"

# V281 On time setup without a resume
.PHONY: prism-v281-test
prism-v281-test:
	python3 -B phase4/test_startup_usb_natural_wait.py "$(PRISM_V33_OUT)" "$(ROM)"

# V282 Enable without an earlier token
.PHONY: prism-v282-test
prism-v282-test:
	python3 -B phase4/test_startup_usb_natural_exit.py "$(PRISM_V33_OUT)" "$(ROM)"

# V283 Scan while the client waits
.PHONY: prism-v283-test
prism-v283-test:
	python3 -B phase4/test_startup_usb_natural_repeat.py "$(PRISM_V33_OUT)" "$(ROM)"

# V284 Direct completion of command 22
.PHONY: prism-v284-test
prism-v284-test:
	python3 -B phase4/test_startup_usb_natural_wake.py "$(PRISM_V33_OUT)" "$(ROM)"

# V285 Enable publication on the quiet path
.PHONY: prism-v285-test
prism-v285-test:
	python3 -B phase4/test_startup_usb_natural_stop.py "$(PRISM_V33_OUT)" "$(ROM)"

# V286 Kind 1 before enable publication
.PHONY: prism-v286-test
prism-v286-test:
	python3 -B phase4/test_startup_usb_natural_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V287 Late notification to the waiting driver
.PHONY: prism-v287-test
prism-v287-test:
	python3 -B phase4/test_startup_usb_natural_queue.py "$(PRISM_V33_OUT)" "$(ROM)"

# V288 Kind 1 after enable publication
.PHONY: prism-v288-test
prism-v288-test:
	python3 -B phase4/test_startup_usb_natural_retry.py "$(PRISM_V33_OUT)" "$(ROM)"

# V289 Command 27 without signal reuse
.PHONY: prism-v289-test
prism-v289-test:
	python3 -B phase4/test_startup_usb_natural_drive.py "$(PRISM_V33_OUT)" "$(ROM)"

# V290 Matched completion before the close
.PHONY: prism-v290-test
prism-v290-test:
	python3 -B phase4/test_startup_usb_natural_usb.py "$(PRISM_V33_OUT)" "$(ROM)"

# V291 Direct stop on the interrupt path
.PHONY: prism-v291-test
prism-v291-test:
	python3 -B phase4/test_startup_usb_natural_client.py "$(PRISM_V33_OUT)" "$(ROM)"

# V292 Retirement with no surplus signal
.PHONY: prism-v292-test
prism-v292-test:
	python3 -B phase4/test_startup_usb_natural_result.py "$(PRISM_V33_OUT)" "$(ROM)"

# V293 Two live timers in USB setup
.PHONY: prism-v293-test
prism-v293-test:
	python3 -B phase4/test_startup_usb_natural_release.py "$(PRISM_V33_OUT)" "$(ROM)"

# V294 First wake on the shared timer list
.PHONY: prism-v294-test
prism-v294-test:
	python3 -B phase4/test_startup_usb_natural_worker.py "$(PRISM_V33_OUT)" "$(ROM)"

# V295 Cold open after the worker sleep
.PHONY: prism-v295-test
prism-v295-test:
	python3 -B phase4/test_startup_usb_natural_finish.py "$(PRISM_V33_OUT)" "$(ROM)"

# V296 Delayed worker wake before setup expiry
.PHONY: prism-v296-test
prism-v296-test:
	python3 -B phase4/test_startup_usb_natural_time.py "$(PRISM_V33_OUT)" "$(ROM)"

# V297 Both USB timers due together
.PHONY: prism-v297-test
prism-v297-test:
	python3 -B phase4/test_startup_usb_natural_control.py "$(PRISM_V33_OUT)" "$(ROM)"

# V298 Signal order with a fixed worker wake
.PHONY: prism-v298-test
prism-v298-test:
	python3 -B phase4/test_startup_usb_natural_check.py "$(PRISM_V33_OUT)" "$(ROM)"

# V299 Enable completion at its own deadline
.PHONY: prism-v299-test
prism-v299-test:
	python3 -B phase4/test_startup_usb_natural_pair.py "$(PRISM_V33_OUT)" "$(ROM)"

# V300 USB completion ownership and the two timeout paths
.PHONY: prism-v300-test
prism-v300-test:
	python3 -B phase4/test_startup_usb_natural_review.py "$(PRISM_V33_OUT)" "$(ROM)"

# V310 USB setup from the driver queue to the first client wait
.PHONY: prism-v310-test
prism-v310-test:
	python3 -B phase4/test_startup_usb_controller_start.py "$(PRISM_V33_OUT)" "$(ROM)"

# V320 Nested controller deadlines during USB setup and enable
.PHONY: prism-v320-test
prism-v320-test:
	python3 -B phase4/test_startup_usb_controller_waits.py "$(PRISM_V33_OUT)" "$(ROM)"

# V330 Three live deadlines during the USB enable scan
.PHONY: prism-v330-test
prism-v330-test:
	python3 -B phase4/test_startup_usb_controller_bus.py "$(PRISM_V33_OUT)" "$(ROM)"

# V340 USB setup while a bulk transfer is pending
.PHONY: prism-v340-test
prism-v340-test:
	python3 -B phase4/test_startup_usb_controller_poll.py "$(PRISM_V33_OUT)" "$(ROM)"

# V350 Late USB callbacks and recovery after a second diagnostic
.PHONY: prism-v350-test
prism-v350-test:
	python3 -B phase4/test_startup_usb_controller_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V360 Mode 3 bulk dispatch and completion ownership
.PHONY: prism-v360-test
prism-v360-test:
	python3 -B phase4/test_startup_usb_bulk_worker.py "$(PRISM_V33_OUT)" "$(ROM)"

# V370 Bulk interrupt delivery and setup after a failed block
.PHONY: prism-v370-test
prism-v370-test:
	python3 -B phase4/test_startup_usb_bulk_waits.py "$(PRISM_V33_OUT)" "$(ROM)"

# V380 Idle cancellation and queued bulk work
.PHONY: prism-v380-test
prism-v380-test:
	python3 -B phase4/test_startup_usb_bulk_cancel.py "$(PRISM_V33_OUT)" "$(ROM)"

# V390 Channel restart and readiness after a missed interrupt
.PHONY: prism-v390-test
prism-v390-test:
	python3 -B phase4/test_startup_usb_bulk_delivery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V400 Setup deadline during bulk restart and independent recovery
.PHONY: prism-v400-test
prism-v400-test:
	python3 -B phase4/test_startup_usb_bulk_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V410 USB error reporting through the property queue
.PHONY: prism-v410-test
prism-v410-test:
	python3 -B phase4/test_startup_usb_report_queue.py "$(PRISM_V33_OUT)" "$(ROM)"

# V420 Registration order and the first saved error
.PHONY: prism-v420-test
prism-v420-test:
	python3 -B phase4/test_startup_usb_report_owner.py "$(PRISM_V33_OUT)" "$(ROM)"

# V430 Abort dispatch and serial sender gates
.PHONY: prism-v430-test
prism-v430-test:
	python3 -B phase4/test_startup_usb_abort_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V440 Serial abort pauses and local completion
.PHONY: prism-v440-test
prism-v440-test:
	python3 -B phase4/test_startup_usb_abort_result.py "$(PRISM_V33_OUT)" "$(ROM)"

# V450 Startup recovery after the USB diagnostic and serial abort
.PHONY: prism-v450-test
prism-v450-test:
	python3 -B phase4/test_startup_usb_abort_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V460 Incoming abort candidates and property lookup
.PHONY: prism-v460-test
prism-v460-test:
	python3 -B phase4/test_startup_usb_abort_input.py "$(PRISM_V33_OUT)" "$(ROM)"

# V470 Receiving candidate replies through the serial handlers
.PHONY: prism-v470-test
prism-v470-test:
	python3 -B phase4/test_startup_usb_abort_receive.py "$(PRISM_V33_OUT)" "$(ROM)"

# V480 Property handoff before manager suspension
.PHONY: prism-v480-test
prism-v480-test:
	python3 -B phase4/test_startup_usb_report_wake.py "$(PRISM_V33_OUT)" "$(ROM)"

# V490 Incoming power abort and the two stage sequence
.PHONY: prism-v490-test
prism-v490-test:
	python3 -B phase4/test_startup_usb_abort_schedule.py "$(PRISM_V33_OUT)" "$(ROM)"

# V500 Power callback order and independent startup recovery
.PHONY: prism-v500-test
prism-v500-test:
	python3 -B phase4/test_startup_usb_abort_review.py "$(PRISM_V33_OUT)" "$(ROM)"

# V510 Power property delivery after the USB abort
.PHONY: prism-v510-test
prism-v510-test:
	python3 -B phase4/test_startup_usb_power_request.py "$(PRISM_V33_OUT)" "$(ROM)"

# V520 Inline second stage callback and timer ordering
.PHONY: prism-v520-test
prism-v520-test:
	python3 -B phase4/test_startup_usb_power_inline.py "$(PRISM_V33_OUT)" "$(ROM)"

# V530 Queued power callback through the GUI and controller
.PHONY: prism-v530-test
prism-v530-test:
	python3 -B phase4/test_startup_usb_power_gui.py "$(PRISM_V33_OUT)" "$(ROM)"

# V540 Power acknowledgment and serial frame order
.PHONY: prism-v540-test
prism-v540-test:
	python3 -B phase4/test_startup_usb_power_release.py "$(PRISM_V33_OUT)" "$(ROM)"

# V550 Power transfer and independent USB startup recovery
.PHONY: prism-v550-test
prism-v550-test:
	python3 -B phase4/test_startup_usb_power_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V560 Processor completion vectors and semaphore ownership
.PHONY: prism-v560-test
prism-v560-test:
	python3 -B phase4/test_startup_usb_ipc_vector.py "$(PRISM_V33_OUT)" "$(ROM)"

# V570 Native processor wait and deadline
.PHONY: prism-v570-test
prism-v570-test:
	python3 -B phase4/test_startup_usb_ipc_wait.py "$(PRISM_V33_OUT)" "$(ROM)"

# V580 Two task suspensions after the processor timeout
.PHONY: prism-v580-test
prism-v580-test:
	python3 -B phase4/test_startup_usb_ipc_assert.py "$(PRISM_V33_OUT)" "$(ROM)"

# V590 Processor interrupt ordering at the timeout boundary
.PHONY: prism-v590-test
prism-v590-test:
	python3 -B phase4/test_startup_usb_ipc_late.py "$(PRISM_V33_OUT)" "$(ROM)"

# V600 USB release during a processor wait and the reboot request
.PHONY: prism-v600-test
prism-v600-test:
	python3 -B phase4/test_startup_usb_ipc_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V610 Reboot requests from two completion dialogs
.PHONY: prism-v610-test
prism-v610-test:
	python3 -B phase4/test_startup_reboot_dialog.py "$(PRISM_V33_OUT)" "$(ROM)"

# V620 How the controller delivers item six
.PHONY: prism-v620-test
prism-v620-test:
	python3 -B phase4/test_startup_reboot_dispatch.py "$(PRISM_V33_OUT)" "$(ROM)"

# V630 Native response of the focused completion item
.PHONY: prism-v630-test
prism-v630-test:
	python3 -B phase4/test_startup_reboot_item.py "$(PRISM_V33_OUT)" "$(ROM)"

# V640 UI lock replies and the two direct reboot property callers
.PHONY: prism-v640-test
prism-v640-test:
	python3 -B phase4/test_startup_reboot_sources.py "$(PRISM_V33_OUT)" "$(ROM)"

# V650 Processor interrupt return and the startup clock
.PHONY: prism-v650-test
prism-v650-test:
	python3 -B phase4/test_startup_reboot_timing.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_reboot_clock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V660 Receive signal order and the last input poll
.PHONY: prism-v660-test
prism-v660-test:
	python3 -B phase4/test_startup_ipc_receive_signal.py "$(PRISM_V33_OUT)" "$(ROM)"

# V670 Exact command lookup and the extra registry check
.PHONY: prism-v670-test
prism-v670-test:
	python3 -B phase4/test_startup_ipc_receive_owner.py "$(PRISM_V33_OUT)" "$(ROM)"

# V680 Paired command delivery and the power task
.PHONY: prism-v680-test
prism-v680-test:
	python3 -B phase4/test_startup_ipc_paired_delivery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V690 The stored clock sets the processor deadline
.PHONY: prism-v690-test
prism-v690-test:
	python3 -B phase4/test_startup_ipc_clock_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V700 Continuous timer interrupts after the power timeout
.PHONY: prism-v700-test
prism-v700-test:
	python3 -B phase4/test_startup_ipc_idle_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V710 Resource timer duration and repeated work
.PHONY: prism-v710-test
prism-v710-test:
	python3 -B phase4/test_startup_resource_interval.py "$(PRISM_V33_OUT)" "$(ROM)"

# V720 Resource handoff and interrupt return
.PHONY: prism-v720-test
prism-v720-test:
	python3 -B phase4/test_startup_resource_handoff.py "$(PRISM_V33_OUT)" "$(ROM)"

# V730 Readiness at the deferred resource visit
.PHONY: prism-v730-test
prism-v730-test:
	python3 -B phase4/test_startup_resource_worker_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V740 Returning to the sleeping resource worker
.PHONY: prism-v740-test
prism-v740-test:
	python3 -B phase4/test_startup_resource_power_clock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V750 Resource and power tasks on a shared clock
.PHONY: prism-v750-test
prism-v750-test:
	python3 -B phase4/test_startup_resource_supervision.py "$(PRISM_V33_OUT)" "$(ROM)"

# V760 Peer packet timing across resource expiry
.PHONY: prism-v760-test
prism-v760-test:
	python3 -B phase4/test_startup_resource_peer_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V770 Storage properties request resource work
.PHONY: prism-v770-test
prism-v770-test:
	python3 -B phase4/test_startup_resource_ready_gate.py "$(PRISM_V33_OUT)" "$(ROM)"

# V780 One peer packet and a storage correction
.PHONY: prism-v780-test
prism-v780-test:
	python3 -B phase4/test_startup_resource_publication.py "$(PRISM_V33_OUT)" "$(ROM)"

# V790 FileMgr results on the restored resource worker
.PHONY: prism-v790-test
prism-v790-test:
	python3 -B phase4/test_startup_resource_usb_delivery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V800 Storage completion and independent USB recovery
.PHONY: prism-v800-test
prism-v800-test:
	python3 -B phase4/test_startup_resource_resume_review.py "$(PRISM_V33_OUT)" "$(ROM)"

# V810 Startup stage queue consumption
.PHONY: prism-v810-test
prism-v810-test:
	python3 -B phase4/test_startup_stage_consumer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V820 Blocked stage consumer and FileMgr delivery
.PHONY: prism-v820-test
prism-v820-test:
	python3 -B phase4/test_startup_stage_handoff.py "$(PRISM_V33_OUT)" "$(ROM)"

# V830 USB30Drv command builder coverage
.PHONY: prism-v830-test
prism-v830-test:
	python3 -B phase4/test_startup_stage_usb_command.py "$(PRISM_V33_OUT)" "$(ROM)"

# V840 Driver completion and lock ownership
.PHONY: prism-v840-test
prism-v840-test:
	python3 -B phase4/test_startup_stage_usb_queue.py "$(PRISM_V33_OUT)" "$(ROM)"

# V850 Stage registration and independent USB recovery
.PHONY: prism-v850-test
prism-v850-test:
	python3 -B phase4/test_startup_stage_usb_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V860 Property and FileMgr receive order
.PHONY: prism-v860-test
prism-v860-test:
	python3 -B phase4/test_startup_stage_service_fifo.py "$(PRISM_V33_OUT)" "$(ROM)"

# V870 Registration delivery and FileMgr defaults
.PHONY: prism-v870-test
prism-v870-test:
	python3 -B phase4/test_startup_stage_property_delivery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V880 FileMgr prepare and count delivery
.PHONY: prism-v880-test
prism-v880-test:
	python3 -B phase4/test_startup_stage_file_completion.py "$(PRISM_V33_OUT)" "$(ROM)"

# V890 File and peer callbacks through index four
.PHONY: prism-v890-test
prism-v890-test:
	python3 -B phase4/test_startup_stage_natural_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V900 Property scheduling and USB recovery
.PHONY: prism-v900-test
prism-v900-test:
	python3 -B phase4/test_startup_stage_service_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_stage_preemption.py "$(PRISM_V33_OUT)" "$(ROM)"

# V910 Peer response and startup timing
.PHONY: prism-v910-test
prism-v910-test:
	python3 -B phase4/test_startup_stage_peer_response.py "$(PRISM_V33_OUT)" "$(ROM)"

# V920 Property selection and FileMgr delivery
.PHONY: prism-v920-test
prism-v920-test:
	python3 -B phase4/test_startup_stage_provider_choice.py "$(PRISM_V33_OUT)" "$(ROM)"

# V930 Drive worker and readiness results
.PHONY: prism-v930-test
prism-v930-test:
	python3 -B phase4/test_startup_stage_drive_ready.py "$(PRISM_V33_OUT)" "$(ROM)"

# V940 Index 4 property delivery
.PHONY: prism-v940-test
prism-v940-test:
	python3 -B phase4/test_startup_stage_fourth_consumer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V950 Index 4 completion and USB recovery
.PHONY: prism-v950-test
prism-v950-test:
	python3 -B phase4/test_startup_stage_fourth_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_stage_fourth_queue.py "$(PRISM_V33_OUT)" "$(ROM)"

# V960 Index 5 and terminal property delivery
.PHONY: prism-v960-test
prism-v960-test:
	python3 -B phase4/test_startup_stage_fifth_consumer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V970 Client state and callback registration
.PHONY: prism-v970-test
prism-v970-test:
	python3 -B phase4/test_startup_stage_client_setup.py "$(PRISM_V33_OUT)" "$(ROM)"

# V980 Repeated notices after client registration
.PHONY: prism-v980-test
prism-v980-test:
	python3 -B phase4/test_startup_stage_client_wait.py "$(PRISM_V33_OUT)" "$(ROM)"

# V990 Peer wait across the resource timer
.PHONY: prism-v990-test
prism-v990-test:
	python3 -B phase4/test_startup_stage_peer_clock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1000 Sequencer return and independent USB recovery
.PHONY: prism-v1000-test
prism-v1000-test:
	python3 -B phase4/test_startup_stage_fifth_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_stage_retired_clock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1010 Task exit and replacement selection
.PHONY: prism-v1010-test
prism-v1010-test:
	python3 -B phase4/test_startup_task_exit.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1020 Sequencer through OS task retirement
.PHONY: prism-v1020-test
prism-v1020-test:
	python3 -B phase4/test_startup_task_retirement.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1030 USB30Drv queue and dispatch ownership
.PHONY: prism-v1030-test
prism-v1030-test:
	python3 -B phase4/test_startup_usb_command_routes.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1040 Peer reception across the resource deadline
.PHONY: prism-v1040-test
prism-v1040-test:
	python3 -B phase4/test_startup_peer_delivery_clock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1050 Idle restore and USB recovery after task exit
.PHONY: prism-v1050-test
prism-v1050-test:
	python3 -B phase4/test_startup_retirement_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1060 USB30Drv alternate entries and queue teardown
.PHONY: prism-v1060-test
prism-v1060-test:
	python3 -B phase4/test_startup_usb_setup_routes.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1070 Local receiver ownership of the final reply
.PHONY: prism-v1070-test
prism-v1070-test:
	python3 -B phase4/test_startup_peer_reply_owner.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1080 Return from the receive interrupt to the original waiter
.PHONY: prism-v1080-test
prism-v1080-test:
	python3 -B phase4/test_startup_peer_retry_irq.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1090 Which queue receives message two
.PHONY: prism-v1090-test
prism-v1090-test:
	python3 -B phase4/test_startup_usb_manager_return.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1100 USB completion after an explicit manager resume
.PHONY: prism-v1100-test
prism-v1100-test:
	python3 -B phase4/test_startup_usb_recovery_compare.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1110 USB interrupt registration and the waiting driver
.PHONY: prism-v1110-test
prism-v1110-test:
	python3 -B phase4/test_startup_usb_registered_irq.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1120 Which command wakes the stop waiter
.PHONY: prism-v1120-test
prism-v1120-test:
	python3 -B phase4/test_startup_usb_retained_credit.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1130 Polling and repeat events on the outgoing peer request
.PHONY: prism-v1130-test
prism-v1130-test:
	python3 -B phase4/test_startup_peer_retry_clock.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1140 Successive peer records and final word ownership
.PHONY: prism-v1140-test
prism-v1140-test:
	python3 -B phase4/test_startup_peer_next_transfer.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1150 USB recovery before client registration
.PHONY: prism-v1150-test
prism-v1150-test:
	python3 -B phase4/test_startup_usb_independent_return.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_peer_late_word.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1160 Where the default USB reply handlers come from
.PHONY: prism-v1160-test
prism-v1160-test:
	python3 -B phase4/test_startup_usb_callback_image.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1170 Which USB notifications reach the initial client queue
.PHONY: prism-v1170-test
prism-v1170-test:
	python3 -B phase4/test_startup_usb_callback_setup.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1180 When the first open can install reply handlers
.PHONY: prism-v1180-test
prism-v1180-test:
	python3 -B phase4/test_startup_usb_initial_delivery.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1190 Early client scheduling across both state registrations
.PHONY: prism-v1190-test
prism-v1190-test:
	python3 -B phase4/test_startup_usb_registration_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1200 USB reply handling before and after client enable
.PHONY: prism-v1200-test
prism-v1200-test:
	python3 -B phase4/test_startup_usb_callback_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_paired_replies.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1210 First active provider and first open after command 24
.PHONY: prism-v1210-test
prism-v1210-test:
	python3 -B phase4/test_startup_usb_first_state.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1220 Alternate activation after command 27
.PHONY: prism-v1220-test
prism-v1220-test:
	python3 -B phase4/test_startup_usb_first_fallback.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1230 What the scan and the interrupt actually enqueue
.PHONY: prism-v1230-test
prism-v1230-test:
	python3 -B phase4/test_startup_usb_scan_order.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1240 Which reply reaches the client first
.PHONY: prism-v1240-test
prism-v1240-test:
	python3 -B phase4/test_startup_usb_reply_sampling.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1250 Active USB provider while the manager is suspended
.PHONY: prism-v1250-test
prism-v1250-test:
	python3 -B phase4/test_startup_usb_recovery_ordering.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_active_registration.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1260 Who registers the USB state callbacks
.PHONY: prism-v1260-test
prism-v1260-test:
	python3 -B phase4/test_startup_usb_state_callers.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1270 When USB client initialization can run again
.PHONY: prism-v1270-test
prism-v1270-test:
	python3 -B phase4/test_startup_usb_owner_lifetime.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1280 Which registers are sampled after acknowledgement
.PHONY: prism-v1280-test
prism-v1280-test:
	python3 -B phase4/test_startup_usb_ack_samples.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1290 How a channel request follows the pending reply
.PHONY: prism-v1290-test
prism-v1290-test:
	python3 -B phase4/test_startup_usb_ack_handoff.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1300 What a late processor completion wakes after two USB replies
.PHONY: prism-v1300-test
prism-v1300-test:
	python3 -B phase4/test_startup_usb_reset_observation.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_late_power.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1310 How named responder dispatch reaches the owner guard
.PHONY: prism-v1310-test
prism-v1310-test:
	python3 -B phase4/test_startup_usb_responder_table.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1320 Which length the channel receiver uses
.PHONY: prism-v1320-test
prism-v1320-test:
	python3 -B phase4/test_startup_usb_channel_receive.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1330 What the channel completion event reports
.PHONY: prism-v1330-test
prism-v1330-test:
	python3 -B phase4/test_startup_usb_channel_finish.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1340 When a peer reply can update status after the copy
.PHONY: prism-v1340-test
prism-v1340-test:
	python3 -B phase4/test_startup_usb_peer_window.py "$(PRISM_V33_OUT)" "$(ROM)"

# V1350 Which task receives a channel event or late power signal
.PHONY: prism-v1350-test
prism-v1350-test:
	python3 -B phase4/test_startup_usb_window_recovery.py "$(PRISM_V33_OUT)" "$(ROM)"
	python3 -B phase4/test_startup_usb_channel_consumer.py "$(PRISM_V33_OUT)" "$(ROM)"
