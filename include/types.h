// types.h — PC-port adaptation of NitroSDK base types.
// Original (docs/reference/raw/projects/fossil-fighters-decomp/include/types.h)
// used `unsigned long` for u32/s32, which is 64-bit on LP64 Linux. Fixed-width
// types below keep 32-bit semantics matching the NDS ARM target.
#ifndef TYPES_H
#define TYPES_H

#include <stdint.h>

typedef uint8_t  u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int8_t   s8;
typedef int16_t  s16;
typedef int32_t  s32;
typedef uint64_t u64;
typedef int64_t  s64;

typedef volatile u32 vu32;
typedef volatile u16 vu16;
typedef volatile u64 vu64;
typedef volatile u8  vu8;

typedef int BOOL;
#define TRUE 1
#define FALSE 0

#ifndef NULL
#define NULL 0
#endif

typedef s32 fx32;   // 20.12 fixed point
#define FX32_SHIFT 12

#endif
