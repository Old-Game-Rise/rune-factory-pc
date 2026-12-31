// N1b decompiled boot/main-loop region (auto-generated)
// Program: arm9.bin
// targets: 29

// ===== 02000950 FUN_02000950 =====

undefined4 FUN_02000950(int param_1)

{
  bool bVar1;
  undefined1 *puVar2;
  ushort uVar3;
  uint uVar4;
  undefined1 *puVar5;
  undefined1 *puVar6;
  ushort *puVar7;
  byte *pbVar8;
  byte bVar9;
  int iVar10;
  int iVar11;
  
  if (param_1 != 0) {
    puVar5 = (undefined1 *)(param_1 + *(int *)(param_1 + -4));
    puVar7 = (ushort *)(param_1 - (*(uint *)(param_1 + -8) >> 0x18));
    uVar4 = param_1 - (*(uint *)(param_1 + -8) & 0xffffff);
    puVar6 = puVar5;
    while ((int)uVar4 < (int)puVar7) {
      puVar7 = (ushort *)((int)puVar7 + -1);
      bVar9 = *(byte *)puVar7;
      iVar10 = 8;
      while (0 < iVar10) {
        if ((bVar9 & 0x80) == 0) {
          puVar7 = (ushort *)((int)puVar7 + -1);
          puVar6 = puVar6 + -1;
          *puVar6 = *(undefined1 *)puVar7;
        }
        else {
          pbVar8 = (byte *)((int)puVar7 + -1);
          puVar7 = puVar7 + -1;
          uVar3 = *puVar7;
          iVar11 = *pbVar8 + 0x20;
          do {
            puVar2 = puVar6 + (uVar3 & 0xffff0fff) + 2;
            puVar6 = puVar6 + -1;
            *puVar6 = *puVar2;
            bVar1 = 0xf < iVar11;
            iVar11 = iVar11 + -0x10;
          } while (bVar1);
        }
        bVar9 = bVar9 << 1;
        iVar10 = iVar10 + -1;
        if ((int)puVar7 <= (int)uVar4) goto LAB_020009d4;
      }
    }
LAB_020009d4:
    uVar4 = uVar4 & 0xffffffe0;
    do {
      coproc_moveto_Data_Synchronization(0);
      coproc_moveto_Invalidate_Instruction_Cache_by_MVA(uVar4);
      coproc_moveto_Invalidate_Data_Cache_by_MVA(uVar4);
      uVar4 = uVar4 + 0x20;
    } while ((int)uVar4 < (int)puVar5);
  }
  return 0;
}



// ===== 02000b60 FUN_02000b60 =====

void FUN_02000b60(void)

{
  return;
}



// ===== 02001408 FUN_02001408 =====

void FUN_02001408(void)

{
  int *piVar1;
  int iVar2;
  int iVar3;
  code *pcVar4;
  
  iVar2 = FUN_020c25ec(DAT_0200151c);
  piVar1 = DAT_02001528;
  if (iVar2 == 0) {
    *DAT_02001524 = *(int *)(*(int *)(DAT_02001520 + 4) + 0x6c);
    *piVar1 = 1;
  }
  else if (*DAT_02001524 == *(int *)(*(int *)(DAT_02001520 + 4) + 0x6c)) {
    *DAT_02001528 = *DAT_02001528 + 1;
  }
  else {
    FUN_020c2718(DAT_0200151c);
    piVar1 = DAT_02001528;
    *DAT_02001524 = *(int *)(*(int *)(DAT_02001520 + 4) + 0x6c);
    *piVar1 = 1;
  }
  iVar2 = DAT_02001530;
  piVar1 = DAT_0200152c;
  iVar3 = *DAT_0200152c;
  while (0 < iVar3) {
    pcVar4 = *(code **)(iVar2 + (*piVar1 + -1) * 4);
    *piVar1 = *piVar1 + -1;
    (*pcVar4)();
    iVar3 = *piVar1;
  }
  iVar2 = *DAT_02001528;
  *DAT_02001528 = iVar2 + -1;
  if (iVar2 + -1 == 0) {
    FUN_020c26a8(DAT_0200151c);
  }
  if ((code *)*DAT_02001534 != (code *)0x0) {
    (*(code *)*DAT_02001534)();
    *DAT_02001534 = 0;
  }
  FUN_02001b48(0);
  thunk_FUN_0200f810();
  return;
}



// ===== 02001538 FUN_02001538 =====

void FUN_02001538(undefined4 param_1)

{
  if (*DAT_02001580 == 0) {
    FUN_02010e50();
    if ((code *)*DAT_02001584 != (code *)0x0) {
      (*(code *)*DAT_02001584)();
      *DAT_02001584 = 0;
    }
  }
  FUN_02001408(param_1);
  return;
}



// ===== 02001588 FUN_02001588 =====

void FUN_02001588(void)

{
  FUN_020053e0(1);
  *DAT_020015b0 = 1;
  FUN_02001538();
  return;
}



// ===== 020015b4 FUN_020015b4 =====

void FUN_020015b4(void)

{
                    /* WARNING: Could not recover jumptable at 0x020015c0. Too many branches */
                    /* WARNING: Treating indirect jump as call */
  (*DAT_020015c8)(*DAT_020015c4);
  return;
}



// ===== 020015cc FUN_020015cc =====

undefined4 FUN_020015cc(void)

{
  int iVar1;
  int iVar2;
  int iVar3;
  undefined4 uVar4;
  
  iVar1 = DAT_02001634;
  uVar4 = 0;
  iVar3 = 1;
  iVar2 = DAT_02001634;
  do {
    if (((*(uint *)(iVar2 + 4) & 0x3ff) >> 7 != 0) && (iVar2 = FUN_02001b48(), iVar2 != 0)) {
      uVar4 = 0xffffffff;
    }
    if (iVar3 < 3) {
      iVar2 = iVar1 + iVar3 * 0x4c;
      iVar3 = iVar3 + 1;
    }
    else {
      iVar2 = 0;
    }
  } while (iVar2 != 0);
  return uVar4;
}



// ===== 02001638 FUN_02001638 =====

int FUN_02001638(int param_1)

{
  if (param_1 < 0) {
    param_1 = -param_1;
  }
  return param_1;
}



// ===== 02001644 FUN_02001644 =====

void FUN_02001644(undefined4 param_1,undefined4 param_2,undefined4 param_3,undefined4 param_4)

{
  FUN_020020a0(DAT_0200167c,param_1,param_2,param_3,param_4);
  FUN_02001588();
  return;
}



// ===== 02001680 FUN_02001680 =====

int FUN_02001680(undefined4 *param_1,undefined4 *param_2)

{
  int iVar1;
  
  if (param_1[9] - param_1[7] != 0) {
    param_1[10] = param_1[9] - param_1[7];
    if ((param_1[1] & 0x1fff) >> 0xc == 0) {
      FUN_02001748(param_1[7],param_1 + 10);
    }
    iVar1 = (*(code *)param_1[0x10])(*param_1,param_1[7],param_1 + 10,param_1[0x12]);
    if (param_2 != (undefined4 *)0x0) {
      *param_2 = param_1[10];
    }
    if (iVar1 != 0) {
      return iVar1;
    }
    param_1[6] = param_1[6] + param_1[10];
  }
  FUN_02001714(param_1);
  return 0;
}



// ===== 02001714 FUN_02001714 =====

void FUN_02001714(int param_1)

{
  *(undefined4 *)(param_1 + 0x24) = *(undefined4 *)(param_1 + 0x1c);
  *(undefined4 *)(param_1 + 0x28) = *(undefined4 *)(param_1 + 0x20);
  *(uint *)(param_1 + 0x28) =
       *(int *)(param_1 + 0x28) - (*(uint *)(param_1 + 0x18) & *(uint *)(param_1 + 0x2c));
  *(undefined4 *)(param_1 + 0x34) = *(undefined4 *)(param_1 + 0x18);
  return;
}



// ===== 02001748 FUN_02001748 =====

void FUN_02001748(void)

{
  return;
}



// ===== 0200174c FUN_0200174c =====

/* WARNING: Restarted to delay deadcode elimination for space: stack */

undefined4 FUN_0200174c(int param_1,int param_2,int param_3,int param_4)

{
  uint uVar1;
  bool bVar2;
  int iVar3;
  undefined4 uVar4;
  undefined4 uVar5;
  int iVar6;
  uint uVar7;
  uint uStack_28;
  
  iVar3 = FUN_02007664(param_4,0);
  if (iVar3 == 0) {
    FUN_02007664(param_4,0xffffffff);
  }
  uVar7 = param_2 * param_3;
  if (((uVar7 == 0) || (*(char *)(param_4 + 0xd) != '\0')) ||
     (uVar1 = (*(uint *)(param_4 + 4) & 0x3ff) >> 7, uVar1 == 0)) {
    return 0;
  }
  if (uVar1 == 2) {
    FUN_02001fd0();
  }
  bVar2 = true;
  if ((((*(uint *)(param_4 + 4) & 0x1fff) >> 0xc != 0) &&
      (uVar1 = (*(uint *)(param_4 + 4) & 0x7f) >> 5, uVar1 != 2)) && (uVar1 != 1)) {
    bVar2 = false;
  }
  if (((*(uint *)(param_4 + 8) & 7) == 0) && (((*(uint *)(param_4 + 4) & 0x1f) >> 2 & 2) != 0)) {
    *(uint *)(param_4 + 8) = *(uint *)(param_4 + 8) & 0xfffffff8 | 1;
    FUN_02001714(param_4);
  }
  if ((*(uint *)(param_4 + 8) & 7) != 1) {
    *(undefined1 *)(param_4 + 0xd) = 1;
    *(undefined4 *)(param_4 + 0x28) = 0;
    return 0;
  }
  iVar3 = 0;
  if (uVar7 != 0) {
    if ((*(int *)(param_4 + 0x24) != *(int *)(param_4 + 0x1c)) || (bVar2)) {
      *(int *)(param_4 + 0x28) =
           *(int *)(param_4 + 0x20) - (*(int *)(param_4 + 0x24) - *(int *)(param_4 + 0x1c));
      while( true ) {
        iVar6 = 0;
        uStack_28 = *(uint *)(param_4 + 0x28);
        if (uVar7 < *(uint *)(param_4 + 0x28)) {
          uStack_28 = uVar7;
        }
        if ((((*(uint *)(param_4 + 4) & 0x7f) >> 5 == 1) && (uStack_28 != 0)) &&
           (iVar6 = FUN_02001e4c(param_1,10), iVar6 != 0)) {
          uStack_28 = (iVar6 + 1) - param_1;
        }
        if (uStack_28 != 0) {
          FUN_02001f04(*(undefined4 *)(param_4 + 0x24),param_1);
          param_1 = param_1 + uStack_28;
          *(int *)(param_4 + 0x24) = *(int *)(param_4 + 0x24) + uStack_28;
          uVar7 = uVar7 - uStack_28;
          *(uint *)(param_4 + 0x28) = *(int *)(param_4 + 0x28) - uStack_28;
        }
        if ((((*(int *)(param_4 + 0x28) == 0) || (iVar6 != 0)) ||
            ((*(uint *)(param_4 + 4) & 0x7f) >> 5 == 0)) &&
           (iVar6 = FUN_02001680(param_4,0), iVar6 != 0)) break;
        iVar3 = iVar3 + uStack_28;
        if ((uVar7 == 0) || (!bVar2)) goto LAB_02001984;
      }
      *(undefined1 *)(param_4 + 0xd) = 1;
      uVar7 = 0;
      *(undefined4 *)(param_4 + 0x28) = 0;
    }
  }
LAB_02001984:
  if ((uVar7 != 0) && (!bVar2)) {
    uVar5 = *(undefined4 *)(param_4 + 0x1c);
    uVar4 = *(undefined4 *)(param_4 + 0x20);
    *(int *)(param_4 + 0x1c) = param_1;
    *(uint *)(param_4 + 0x20) = uVar7;
    *(uint *)(param_4 + 0x24) = param_1 + uVar7;
    iVar6 = FUN_02001680(param_4,&uStack_28);
    if (iVar6 == 0) {
      iVar3 = iVar3 + uStack_28;
    }
    else {
      *(undefined1 *)(param_4 + 0xd) = 1;
      *(undefined4 *)(param_4 + 0x28) = 0;
    }
    *(undefined4 *)(param_4 + 0x1c) = uVar5;
    *(undefined4 *)(param_4 + 0x20) = uVar4;
    FUN_02001714(param_4);
    *(undefined4 *)(param_4 + 0x28) = 0;
  }
  if ((*(uint *)(param_4 + 4) & 0x7f) >> 5 != 2) {
    *(undefined4 *)(param_4 + 0x28) = 0;
  }
  uVar4 = FUN_0200ee74(iVar3,param_2);
  return uVar4;
}



// ===== 02001a18 FUN_02001a18 =====

undefined4 FUN_02001a18(undefined4 param_1,undefined4 param_2,undefined4 param_3,int param_4)

{
  int iVar1;
  int iVar2;
  undefined4 uVar3;
  int iVar4;
  int iVar5;
  
  if (param_4 == DAT_02001b30) {
    iVar5 = 3;
  }
  else if (param_4 == DAT_02001b34) {
    iVar5 = 4;
  }
  else {
    iVar5 = 5;
  }
  iVar4 = iVar5 * 0x18 + DAT_02001b38;
  iVar2 = FUN_020c25ec(iVar4);
  iVar1 = DAT_02001b44;
  if (iVar2 == 0) {
    *(undefined4 *)(DAT_02001b40 + iVar5 * 4) = *(undefined4 *)(*(int *)(DAT_02001b3c + 4) + 0x6c);
    *(undefined4 *)(iVar1 + iVar5 * 4) = 1;
  }
  else if (*(int *)(DAT_02001b40 + iVar5 * 4) == *(int *)(*(int *)(DAT_02001b3c + 4) + 0x6c)) {
    *(int *)(DAT_02001b44 + iVar5 * 4) = *(int *)(DAT_02001b44 + iVar5 * 4) + 1;
  }
  else {
    FUN_020c2718(iVar4);
    iVar1 = DAT_02001b44;
    *(undefined4 *)(DAT_02001b40 + iVar5 * 4) = *(undefined4 *)(*(int *)(DAT_02001b3c + 4) + 0x6c);
    *(undefined4 *)(iVar1 + iVar5 * 4) = 1;
  }
  uVar3 = FUN_0200174c(param_1,param_2,param_3,param_4);
  iVar1 = DAT_02001b44;
  *(int *)(DAT_02001b44 + iVar5 * 4) = *(int *)(DAT_02001b44 + iVar5 * 4) + -1;
  if (*(int *)(iVar1 + iVar5 * 4) == 0) {
    FUN_020c26a8(iVar4);
  }
  return uVar3;
}



// ===== 02001b48 FUN_02001b48 =====

undefined4 FUN_02001b48(int param_1)

{
  undefined4 uVar1;
  int iVar2;
  
  if (param_1 == 0) {
    uVar1 = FUN_020015cc();
    return uVar1;
  }
  if ((*(char *)(param_1 + 0xd) != '\0') || ((*(uint *)(param_1 + 4) & 0x3ff) >> 7 == 0)) {
    return 0xffffffff;
  }
  if ((*(uint *)(param_1 + 4) & 0x1f) >> 2 == 1) {
    return 0;
  }
  if (2 < (*(uint *)(param_1 + 8) & 7)) {
    *(uint *)(param_1 + 8) = *(uint *)(param_1 + 8) & 0xfffffff8 | 2;
  }
  if ((*(uint *)(param_1 + 8) & 7) == 2) {
    *(undefined4 *)(param_1 + 0x28) = 0;
  }
  if ((*(uint *)(param_1 + 8) & 7) != 1) {
    *(uint *)(param_1 + 8) = *(uint *)(param_1 + 8) & 0xfffffff8;
    return 0;
  }
  iVar2 = FUN_02001680(param_1,0);
  if (iVar2 == 0) {
    *(uint *)(param_1 + 8) = *(uint *)(param_1 + 8) & 0xfffffff8;
    *(undefined4 *)(param_1 + 0x18) = 0;
    *(undefined4 *)(param_1 + 0x28) = 0;
    return 0;
  }
  *(undefined1 *)(param_1 + 0xd) = 1;
  *(undefined4 *)(param_1 + 0x28) = 0;
  return 0xffffffff;
}



// ===== 02001c30 FUN_02001c30 =====

void FUN_02001c30(undefined4 param_1,undefined4 param_2,int param_3)

{
  int local_10 [2];
  
  FUN_0200a470(param_1,param_2,local_10);
  local_10[0] = local_10[0] + param_3;
  FUN_0200a530();
  return;
}



// ===== 02001c5c FUN_02001c5c =====

uint FUN_02001c5c(int param_1,short *param_2,uint param_3)

{
  int iVar1;
  uint uVar2;
  undefined1 auStack_20 [4];
  
  uVar2 = 0;
  if ((param_1 == 0) || (param_2 == (short *)0x0)) {
    return 0;
  }
  while( true ) {
    if (*param_2 == 0) {
      *(undefined1 *)(param_1 + uVar2) = 0;
      return uVar2;
    }
    param_2 = param_2 + 1;
    iVar1 = FUN_02001d78(auStack_20);
    if (param_3 < uVar2 + iVar1) break;
    FUN_02005744(param_1 + uVar2,auStack_20,iVar1);
    uVar2 = uVar2 + iVar1;
    if (param_3 < uVar2) {
      return uVar2;
    }
  }
  return uVar2;
}



// ===== 02001ce8 FUN_02001ce8 =====

uint FUN_02001ce8(undefined2 *param_1,char *param_2,uint param_3)

{
  int iVar1;
  int iVar2;
  uint uVar3;
  
  iVar1 = FUN_02005870(param_2);
  if (param_1 == (undefined2 *)0x0) {
    uVar3 = 0;
  }
  else {
    uVar3 = 0;
    if (param_3 != 0) {
      do {
        if (*param_2 == '\0') {
          *param_1 = 0;
          return uVar3;
        }
        iVar2 = FUN_02001de8(param_1,param_2,iVar1);
        param_1 = param_1 + 1;
        if (iVar2 < 1) {
          return 0xffffffff;
        }
        param_2 = param_2 + iVar2;
        iVar1 = iVar1 - iVar2;
        uVar3 = uVar3 + 1;
      } while (uVar3 < param_3);
    }
  }
  return uVar3;
}



// ===== 02001d78 FUN_02001d78 =====

void FUN_02001d78(void)

{
  (**(code **)(*(int *)(DAT_02001d98 + 8) + 4))();
  return;
}



// ===== 02001d9c FUN_02001d9c =====

bool FUN_02001d9c(undefined1 *param_1,undefined1 param_2)

{
  if (param_1 != (undefined1 *)0x0) {
    *param_1 = param_2;
  }
  return param_1 != (undefined1 *)0x0;
}



// ===== 02001db0 FUN_02001db0 =====

uint FUN_02001db0(ushort *param_1,byte *param_2,int param_3)

{
  if (param_2 == (byte *)0x0) {
    return 0;
  }
  if (param_3 == 0) {
    return 0xffffffff;
  }
  if (param_1 != (ushort *)0x0) {
    *param_1 = (ushort)*param_2;
  }
  return (uint)(*param_2 != 0);
}



// ===== 02001de8 FUN_02001de8 =====

void FUN_02001de8(void)

{
  (*(code *)**(undefined4 **)(DAT_02001e08 + 8))();
  return;
}



// ===== 02001e4c FUN_02001e4c =====

char * FUN_02001e4c(int param_1,char param_2,int param_3)

{
  char *pcVar1;
  
  pcVar1 = (char *)(param_1 + param_3);
  while( true ) {
    if (param_3 == 0) {
      return (char *)0x0;
    }
    pcVar1 = pcVar1 + -1;
    if (*pcVar1 == param_2) break;
    param_3 = param_3 + -1;
  }
  return pcVar1;
}



// ===== 02001e78 FUN_02001e78 =====

char * FUN_02001e78(char *param_1,char param_2,int param_3)

{
  while( true ) {
    if (param_3 == 0) {
      return (char *)0x0;
    }
    if (*param_1 == param_2) break;
    param_3 = param_3 + -1;
    param_1 = param_1 + 1;
  }
  return param_1;
}



// ===== 02001ea4 FUN_02001ea4 =====

undefined4 FUN_02001ea4(undefined4 param_1)

{
  FUN_02001f24();
  return param_1;
}



// ===== 02001f04 FUN_02001f04 =====

void FUN_02001f04(undefined1 *param_1,undefined1 *param_2,int param_3)

{
  if (param_3 == 0) {
    return;
  }
  do {
    param_3 = param_3 + -1;
    *param_1 = *param_2;
    param_2 = param_2 + 1;
    param_1 = param_1 + 1;
  } while (param_3 != 0);
  return;
}



// ===== 02001f24 FUN_02001f24 =====

void FUN_02001f24(uint *param_1,byte param_2,uint param_3)

{
  uint *puVar1;
  uint uVar2;
  uint uVar3;
  
  uVar3 = (uint)param_2;
  if (0x1f < param_3) {
    uVar2 = -(int)param_1 & 3;
    if (uVar2 != 0) {
      param_3 = param_3 - uVar2;
      puVar1 = param_1;
      do {
        param_1 = (uint *)((int)puVar1 + 1);
        *(byte *)puVar1 = param_2;
        uVar2 = uVar2 - 1;
        puVar1 = param_1;
      } while (uVar2 != 0);
    }
    if (uVar3 != 0) {
      uVar3 = uVar3 | uVar3 << 0x18 | uVar3 << 0x10 | uVar3 << 8;
    }
    for (uVar2 = param_3 >> 5; uVar2 != 0; uVar2 = uVar2 - 1) {
      *param_1 = uVar3;
      param_1[1] = uVar3;
      param_1[2] = uVar3;
      param_1[3] = uVar3;
      param_1[4] = uVar3;
      param_1[5] = uVar3;
      param_1[6] = uVar3;
      param_1[7] = uVar3;
      param_1 = param_1 + 8;
    }
    for (uVar2 = (param_3 & 0x1f) >> 2; uVar2 != 0; uVar2 = uVar2 - 1) {
      *param_1 = uVar3;
      param_1 = param_1 + 1;
    }
    param_3 = param_3 & 3;
  }
  if (param_3 == 0) {
    return;
  }
  do {
    *(byte *)param_1 = (byte)uVar3;
    param_3 = param_3 - 1;
    param_1 = (uint *)((int)param_1 + 1);
  } while (param_3 != 0);
  return;
}



// ===== 02001fd0 FUN_02001fd0 =====

void FUN_02001fd0(void)

{
  return;
}



// ===== 02001fd4 FUN_02001fd4 =====

void FUN_02001fd4(undefined4 param_1,undefined4 param_2,undefined4 param_3,undefined4 param_4)

{
  undefined4 uStack_8;
  undefined4 uStack_4;
  
  uStack_8 = param_3;
  uStack_4 = param_4;
  FUN_02002038(param_1,0xffffffff,param_2,&uStack_8);
  return;
}


