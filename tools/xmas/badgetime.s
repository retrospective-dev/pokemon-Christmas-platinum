@ Christmas Eve clock: in-game hour follows badge count; Christmas Day morning once the game is completed.
@ Called from the end of GetTimeCallback with r4 = RTCState* (time.hour at +32, readInProgress at +4).
    .syntax unified
    .thumb
    .global cave
    .thumb_func
cave:
    push {r4, r5, lr}
    bl SaveData_Ptr
    cmp r0, #0
    beq done
    movs r5, r0
    bl SaveData_GetVarsFlags
    bl SystemFlag_CheckGameCompleted
    cmp r0, #0
    bne christmas_day
    movs r0, r5
    bl SaveData_GetTrainerInfo
    bl TrainerInfo_BadgeCount
    cmp r0, #8
    bls 1f
    movs r0, #8
1:
    adr r1, hour_table
    ldrb r0, [r1, r0]
    b store
christmas_day:
    movs r0, #9
store:
    str r0, [r4, #32]
done:
    movs r0, #0
    str r0, [r4, #4]
    pop {r4, r5, pc}
    .align 2
hour_table:
    .byte 8, 10, 12, 14, 16, 17, 19, 21, 23
    .align 2
