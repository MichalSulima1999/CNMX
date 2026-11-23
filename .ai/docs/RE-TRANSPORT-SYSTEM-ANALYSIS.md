# RE Analysis: Transport System & Coal (Good 66) Transport Failure

**Date:** 2026-11-10
**Tool:** REA (Ghidra 12.1.4) via MCP
**Binary:** CN.PLMOD.exe (SHA256: 86dd6d1602a8c91563ce72550302b4e2e400477e398144d74451514ce5664ef6)

---

## Executive Summary

The transport system fails to move coal (good 66) from charcoal burners to HQ due to **three independent blockers**:

1. **Carrier AI loop limit** — `FUN_00467617` only iterates goods 0..55 (0x37), never reaching good 66
2. **Revmap OOB** — `house_type + 0x37C` has only 66 entries; good 66 overwrites `logicproduction` at +0x484
3. **HQ special-case exclusion** — All HQ stock logic (FUN_004316F3, FUN_00431DDF, FUN_00431B53, FUN_0043179D, FUN_00431944) only handles goods 0xF, 0x1C, 0x1D explicitly; good 66 falls through to broken revmap

Plus a **data configuration requirement**: good 66 must be present in prodmap for job 24 (carrier).

---

## 1. Transport System Architecture

### 1.1 Core Data Structures

| Structure | Address | Description |
|---|---|---|
| `prodmap` | `0x511200 + tribe*0x1AE08 + job*0x400 + 0x6928` | Per-tribe, per-job list of goods to transport. `[0]` = count, `[0x36 + i]` = good IDs |
| `house_type` | `0x5113A0` | Building type definitions, stride 0x624 |
| `revmap` | `house_type + 0x37C` | **66 entries** (0..65), maps good ID → logicstock slot. Good 66 = index 66 = OOB |
| `logicstock` | `house_type + 0x64` | Count of stock entries, followed by 12-byte entries at +0x64 |
| Unit carry flags | `unit + 0x15C + good*4` | "Can carry this good" (set by scheduler) |
| Unit carry flags | `unit + 0x195 + good*1` | "Currently carrying this good" (byte per good) |

### 1.2 Key Functions

| Address | Name | Role |
|---|---|---|
| `0x44A0D9` | `FUN_0044A0D9` | **Main scheduler** — assigns actions to all units each tick |
| `0x467617` | `FUN_00467617` | **Carrier AI** — decides which good to fetch for carrier units (job 24) |
| `0x43267F` | `FUN_0043267F` | **FindOwner** — finds building that accepts a good (20 slots at `bldg+0x644`) |
| `0x431F37` | `FUN_00431F37` | **Revmap lookup** — `house_type + 0x37C + good*4` |
| `0x4316F3` | `FUN_004316F3` | **Gate: can produce/accept** — HQ special cases 0xF/0x1C/0x1D |
| `0x431DDF` | `FUN_00431DDF` | **Gate: can stock** — same HQ special cases |
| `0x431B53` | `FUN_00431B53` | **StockWrite** — writes stock to building, HQ special cases |
| `0x43179D` | `FUN_0043179D` | **HasStock** — checks if building has good available |
| `0x431944` | `FUN_00431944` | **GetStockAmount** — reads stock, HQ special cases |
| `0x431CED` | `FUN_00431CED` | **GetMaxStock** — capacity for good in building |
| `0x42CF8F` | `FUN_0042CF8F` | **IsSpecialGood** — returns 1 for 0x10-0x17, 0x38 |
| `0x4760BF` | `FUN_004760BF` | **Pickup** — carrier picks up good from building |
| `0x468537` | `FUN_00468537` | **Carrier task handler** — case 0xC (deliver) |

---

## 2. Transport Flow (Normal Goods)

```
1. PRODUCTION
   Charcoal burner (job 56) finishes → FUN_00468BAE (ProdFinish)
   → FUN_00431B53 (StockWrite) → coal added to burner's stock

2. SCHEDULER TICK (FUN_0044A0D9)
   For each carrier unit (job 24):
   - Read prodmap for job 24
   - For each good in prodmap:
     * FUN_0042D803 / FUN_0042D97D → can unit carry this good?
     * Set unit+0x15C+good = 1, unit+0x195+good = 1

3. CARRIER AI (FUN_00467617)
   Loop good = 0..55:
   - If good in prodmap AND unit can carry AND building has stock (FUN_0043179D)
   - Score by distance/amount → pick best good
   - Call FUN_0043E09A (AssignAction) with good ID

4. PICKUP (FUN_004760BF)
   - Find source building via FindOwner (FUN_0043267F)
   - FUN_00431DDF (can stock?) → FUN_00431B3D (take from stock)
   - Set unit carry state

5. DELIVERY (FUN_00468537 case 0xC)
   - Find target building via FindOwner (FUN_0043267F)
   - FUN_004316F3 (can accept?) → FUN_00431B53 (StockWrite)
   - Add to target building stock
```

---

## 3. Coal (Good 66) Failure Analysis

### 3.1 Blocker 1: Carrier AI Loop Limit (FUN_00467617)

```c
// FUN_00467617 pseudocode fragment
local_c = 0;
do {
    uVar7 = FUN_0042CF8F(local_c);  // IsSpecialGood(local_c)
    if ((char)uVar7 != '\0') {
        // Special goods (0x10-0x17, 0x38): use different logic
        iVar8 = 0x11 - (uint)bVar1;
    } else {
        // Normal goods: use good ID directly
        iVar8 = local_c;
    }
    // ... check prodmap, stock, distance ...
    local_c = local_c + 1;
} while (local_c < 0x38);  // <-- LOOP LIMIT: 0x37 (55)!
return best_good;
```

**Impact:** Loop terminates at `local_c = 0x37` (55). Goods 56–66 (including coal 66) are **never evaluated**. Carrier AI literally cannot "see" coal.

**Fix required:** Extend loop to 0x43 (67) or 0x7F (127). But this interacts with Blocker 2.

---

### 3.2 Blocker 2: Revmap OOB (FUN_00431F37)

```c
// FUN_00431F37
int __thiscall FUN_00431F37(void *this, int good) {
    int *house_type = (int *)(*(int *)((int)this + 0x14) * 0x624 + 0x5113A0);
    int slot = house_type[0x37C/4 + good];  // 0x37C = 892 bytes = 66 dwords (0..65)
    if (slot == -1) {
        // Fallback for goods 0x12,0x13,0x15,0x16 → 0x3BC; 0x14 → 0x3C0
    }
    return slot;
}
```

- `house_type + 0x37C` = **66 entries** (indices 0..65)
- Good 66 → index 66 → reads `house_type[0x37C/4 + 66]` = `house_type + 0x37C + 0x108` = `house_type + 0x484`
- **Offset 0x484 = `logicproduction` counter** (confirmed in RE docs)
- **Result:** Revmap lookup for coal returns garbage (logicproduction value), corrupting both revmap and logicproduction

**Current protection:** `cnmod_hook` has `hook_gate_431f37` that intercepts and bounds-checks.

**Fix required:** Expand revmap to 67+ entries (matches stack array fix in f430FDA).

---

### 3.3 Blocker 3: HQ Special-Case Exclusion

All HQ (building type 2) stock functions have explicit handling for **only three goods**:

| Function | Special Goods | Good 66 Path |
|---|---|---|
| `FUN_004316F3` (can produce/accept) | 0xF, 0x1C, 0x1D | Falls to revmap → OOB |
| `FUN_00431DDF` (can stock) | 0xF, 0x1C, 0x1D | Falls to revmap → OOB |
| `FUN_00431B53` (StockWrite) | 0xF, 0x1C, 0x1D | Falls to revmap → OOB |
| `FUN_0043179D` (HasStock) | 0xF, 0x1C, 0x1D | Falls to revmap → OOB |
| `FUN_00431944` (GetStockAmount) | 0xF, 0x1C, 0x1D | Falls to revmap → OOB |
| `FUN_00431FA7` (GetStockFraction) | checks `good < 0x42` | 66 ≥ 0x42 → returns 0 |
| `FUN_00431F80` (GetStockFraction2) | checks `good < 0x42` | 66 ≥ 0x42 → returns 0 |
| `FUN_00431CED` (GetMaxStock) | uses revmap index | revmap OOB → garbage capacity |

**Good 66 is explicitly excluded from HQ stock logic.** Even if carrier brings it, HQ cannot accept/store it properly.

---

### 3.4 Blocker 4: Prodmap Configuration (Data)

The `prodmap` for job 24 (carrier) must include good 66. This is populated from data files during initialization. If `cnmx_goods.ini` doesn't register coal with `carry_type`/`carry_source` for job 24, it won't be in prodmap.

**Check:** `CN.PLMOD/types/cnmx_goods.ini` should have entry for good 66 with `job = 24`.

---

### 3.5 Blocker 5: FUN_00431CED Max Stock Calculation

```c
// FUN_00431CED
return *(int *)(0x5113A0 + 0x68 + (house_type*0x83 + good)*0xC) * multiplier;
```

- Index: `house_type*0x83 + good` → for good 66, this is a valid index (table is larger)
- But it reads capacity from house_type table, which may not have entry for good 66
- Returns 0 capacity → building appears full → `FUN_0043179D` returns false

---

## 4. Complete Fix Plan

### 4.1 EtapC Patches (Data/Code)

| Target | Current | Required | Type |
|---|---|---|---|
| `house_type + 0x37C` revmap | 66 entries | **67 entries** (0..66) | Expand array + update all 3 revmap accesses in f430FDA (already done for stack array) |
| Carrier AI loop (FUN_00467617) | `cmp local_c, 0x37` | `cmp local_c, 0x43` (67) or `0x7F` | Patch immediate |
| HQ special cases | Only 0xF,0x1C,0x1D | **Add 0x42 (66)** to all 6 functions | Patch 6× `cmp`/`je` chains |
| FUN_00431FA7/FUN_00431F80 limit | `good < 0x42` | `good < 0x43` | Patch immediate |
| FUN_00431CED capacity table | May lack good 66 entry | Ensure house_type table has entry | Data patch or extend table |

### 4.2 cnmod_hook Patches (Behavior)

| Hook | Current | Required |
|---|---|---|
| `hook_gate_431f37` | Returns safe value for good 66 | Keep (now valid with expanded revmap) |
| `hook_gate_4316f3` | Not present | **Add** — allow HQ to accept good 66 |
| `hook_gate_431ddf` | Not present | **Add** — allow HQ to stock good 66 |
| `hook_gate_431b53` | Not present | **Add** — allow HQ StockWrite for good 66 |
| `hook_gate_43179d` | Not present | **Add** — allow HQ HasStock for good 66 |

### 4.3 Data Configuration

| File | Required Entry |
|---|---|
| `CN.PLMOD/types/cnmx_goods.ini` | `good = 66, landscapetype = 88, job = 24, carry_type = 1, carry_source = 1` |
| `CN.PLMOD/types/houses.ini` | HQ (idx 0): `logicstock 66` already present; verify `revmap` slot allocated |
| `Data/logic/goodtypes.ini` | Good 66 block with `landscapetype 88` (already present) |

---

## 5. Evidence Summary (REA)

| Function | Address | Evidence ID | Key Finding |
|---|---|---|---|
| Carrier AI | 0x467617 | ev_cc88943a... | Loop limit 0x37, misses goods 56-66 |
| Revmap | 0x431F37 | ev_ca2a0d57... | 66 entries, good 66 = OOB at logicproduction |
| Scheduler | 0x44A0D9 | ev_0a3091b1... | Iterates prodmap, sets carry flags |
| FindOwner | 0x43267F | ev_0a3091b1... | 20 slots at bldg+0x644 |
| HQ Gates | 0x4316F3, 0x431DDF, 0x431B53 | ev_0a3091b1... | Only 0xF/0x1C/0x1D special-cased |
| StockRead | 0x431944, 0x43179D | ev_3a29a2b7... | Same HQ special cases |
| MaxStock | 0x431CED | ev_ca2a0d57... | Uses revmap index × multiplier |
| IsSpecialGood | 0x42CF8F | ev_ca2a0d57... | Returns 1 only for 0x10-0x17, 0x38 |
| Pickup | 0x4760BF | ev_cc88943a... | Calls FUN_00431DDF → FUN_00431B3D |

---

## 6. Testing Checklist

After implementing fixes:

- [ ] Carrier AI evaluates good 66 (add log in `hook_gate_4316f3` or scheduler)
- [ ] Coal appears in carrier's prodmap (verify `prodmap` for job 24 contains 66)
- [ ] Carrier pathfinds to charcoal burner (FUN_00467617 returns 66)
- [ ] Pickup succeeds (FUN_004760BF → FUN_00431DDF returns true for good 66)
- [ ] FindOwner returns HQ for good 66 (FUN_0043267F searches 20 slots)
- [ ] HQ accepts coal (FUN_004316F3 returns true for good 66 at HQ)
- [ ] StockWrite succeeds (FUN_00431B53 writes to HQ stock for good 66)
- [ ] HQ panel shows coal in "max resources" (FUN_004A847a loop includes 66)
- [ ] No revmap OOB crashes (hook_gate_431f37 not triggered for good 66)
- [ ] Save/load works with coal in HQ stock

---

## 7. Files to Modify

| File | Changes |
|---|---|
| `etapa_gen/patches_ext.h` | 8–12 new patches (revmap expand, carrier AI loop, HQ special cases, FUN_00431FA7/F80 limits) |
| `cnmod_hook/src/main.cpp` | 4 new hooks (4316F3, 431DDF, 431B53, 43179D) + install in `install_hooks()` |
| `CN.PLMOD/types/cnmx_goods.ini` | Verify good 66 has `job = 24` |
| `CN.PLMOD/types/houses.ini` | Verify HQ `logicstock 66` and revmap slot |

---

## 8. Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Revmap expand breaks other building types | Medium | High | Test all building types' logicstock |
| HQ special-case patches miss a function | Medium | Medium | Audit all 6 HQ stock functions |
| Carrier AI loop extend causes perf issue | Low | Low | 67 vs 55 iterations negligible |
| Prodmap not updated for good 66 | High | High | Verify cnmx_goods.ini registration |
| Save/load corruption from revmap change | Low | High | Test save/load with coal in HQ |

---

*Generated by REA-assisted analysis. All pseudocode derived from Ghidra 12.1.4 decompilation via REA MCP.*