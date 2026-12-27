// Title-specific compatibility & feature hooks for 25 to Life
// (Original Xbox NTSC-U, default.xbe SHA-1 86ea48a7dfebcd5b863a28bc2d3b69dcd27aa603, XDK 5849).
#include "xdk/hle.h"
#include "xdk/d3d8.h"
#include "common/options.h"
#include "core/log.h"
#include "kernel/memory.h"

#include <chrono>

// 0x002CEB30: D3DDevice_GetDisplayFieldStatus(D3DFIELD_STATUS* pStatus), stdcall, ret 4.
// XMVDecoder_GetNextFrame paces video frames against pStatus->VBlankCount (offset +4).
// The HLE D3D device does not run the NV2A VBlank ISR, so provide a monotonic 60 Hz counter.
X86_FUNC(sub_002CEB30) {
    (void)base;
    static const auto t0 = std::chrono::steady_clock::now();
    const auto us = std::chrono::duration_cast<std::chrono::microseconds>(
                        std::chrono::steady_clock::now() - t0)
                        .count();
    const uint32_t vblank = uint32_t((us * 60) / 1000000) + 1;
    uint32_t status_va = kernel::R32(ctx.esp + 4);
    if (status_va) {
        kernel::W32(status_va + 0, 0);       // D3DFIELD_PROGRESSIVE
        kernel::W32(status_va + 4, vblank);  // VBlankCount (60 Hz)
    }
    uint32_t dev = kernel::R32(0x002DE8B8);  // D3D_pDevice
    if (dev) kernel::W32(dev + 0x1DE8, vblank);
    kernel::Return(ctx, 0, 1);
}

// 0x002DAA90: D3DDevice_GetOverlayUpdateStatus() -> BOOL (stdcall, ret 0).
// XMV playback waits on this between overlay frames. Always report ready (1).
X86_FUNC(sub_002DAA90) {
    (void)base;
    kernel::Return(ctx, 1, 0);
}

// 0x002DAAB0: D3DDevice_UpdateOverlay(surface, pSrcRect, pDstRect, bColorKey, dwColorKey), stdcall, ret 20.
// Presents YUY2 XMV video frames via the deko3d overlay path.
X86_FUNC(sub_002DAAB0) {
    (void)base;
    uint32_t surface = kernel::R32(ctx.esp + 4);
    uint32_t src_va = kernel::R32(ctx.esp + 8);
    uint32_t dst_va = kernel::R32(ctx.esp + 12);
    d3d::UpdateOverlay(surface, src_va, dst_va);
    kernel::Return(ctx, 0, 5);
}

// 0x002E10B6: XOnlineGetUsers(PXONLINE_USER pUsers, DWORD* pcUsers), stdcall, ret 8.
// UIXEngine::Initialize calls this during startup; since XOnlineStartup is stubbed offline,
// return S_OK with 0 online users instead of failing and triggering the Dirty Disc screen.
X86_FUNC(sub_002E10B6) {
    (void)base;
    uint32_t pc_users = kernel::R32(ctx.esp + 8);
    if (pc_users) kernel::W32(pc_users, 0);
    kernel::Return(ctx, 0, 2);
}

// 0x001F5F80: ShowDirtyDiscError() — log exact caller and failing path [0x00443028] before entering loop.
X86_EXTERN_FUNC(__imp__sub_001F5F80);
X86_FUNC(sub_001F5F80) {
    uint32_t ret_va = kernel::R32(ctx.esp);
    uint32_t path_va = kernel::R32(0x00443028);
    const char* path = (path_va >= 0x10000 && path_va < 0x10000000)
                           ? static_cast<const char*>(kernel::HostPtr(path_va))
                           : "(none)";
    LOGE("25tolife: ShowDirtyDiscError called from 0x%08X! [0x443028]=0x%08X ('%.128s')",
         ret_va, path_va, path ? path : "(null)");
    __imp__sub_001F5F80(ctx, base);
}

namespace game::cheats {
void RequestUnlock(Unlock) {}
void RequestRefill(int) {}
void Tick(X86Context&) {}
}  // namespace game::cheats
