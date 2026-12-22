; ======================================================================
;  Fireplace Classic - milestone 4: garland bulbs, settings page, config
; ======================================================================

; ---- garland bulbs: the DLI at line 65 loads PF1 as an immediate
; (lt_bulb); poke the operand so the bulbs fade through 4 colours.
bulbs
        inc bulb_i              ; bulbs
        lda bulb_i
        and #31
        lsr
        tax
        lda bfade,x
        sta tmp
        lda bulb_i
        lsr
        lsr
        lsr
        lsr
        lsr
        and #3
        tax
        lda bhue,x
        ora tmp
        sta lt_bulb+1
        rts
bfade   .byte 4,6,8,10,10,10,10,10,10,10,10,10,10,8,6,4
bhue    .byte $40,$C0,$80,$10

; ======================================================================
;  Settings: values, apply, FIRECLAS.CFG load/save (same layout as the
;  VBXE version's FIREPLAC.CFG, magic 'C')
; ======================================================================
cfg     .byte 'C',1             ; magic, version
c_fsize .byte 1                 ; 0 small 1 medium 2 roaring
c_music .byte 1                 ; 0 off 1 in order 2 shuffle
c_crack .byte 1
c_snow  .byte 1
c_stock .byte 1
c_garl  .byte 1
c_cand  .byte 1
msgstat .byte 0                 ; 0 -, 1 saved, 2 failed
CFG_LEN = 9
cfgbuf  .byte 0,0,0,0,0,0,0,0,0
cfgmax  .byte 3,3,2,2,2,2,2     ; values per setting
fname   .byte 'D:FIRECLAS.CFG',$9B

apply_all
        lda c_fsize
        jsr setsize
        lda c_crack
        sta crk_on
        jsr apply_music
        jmp deco_apply

apply_music
        lda c_music
        beq @+
        lda #1
@       sta mus_on
        rts

; stockings / garland / candles: patch the screen bytes on or off
deco_apply
        ldx #0
        lda c_stock
        jsr deco_patch
        ldx #1
        lda c_garl
        jsr deco_patch
        ldx #2
        lda c_cand
; X = decoration, A = 0 off / else on.  Patch runs: lo, hi, len,
; len "on" bytes, len "off" bytes; len 0 ends the list
deco_patch
        sta t2
        lda pt_lo,x
        sta rp
        lda pt_hi,x
        sta rp+1
dp_run  ldy #0
        lda (rp),y
        sta wp
        iny
        lda (rp),y
        sta wp+1
        iny
        lda (rp),y
        beq dp_x
        sta cnt
        lda rp                  ; pm = first "on" byte
        clc
        adc #3
        sta pm
        lda rp+1
        adc #0
        sta pm+1
        lda t2
        bne @+
        lda pm                  ; off: skip the "on" bytes
        clc
        adc cnt
        sta pm
        bcc @+
        inc pm+1
@       ldy cnt
        dey
@       lda (pm),y
        sta (wp),y
        dey
        bpl @-
        lda cnt                 ; next run: rp += 3 + 2*len
        asl
        clc
        adc #3
        adc rp
        sta rp
        bcc dp_run
        inc rp+1
        bne dp_run
dp_x    rts
pt_lo   .byte <pt_stock,<pt_garl,<pt_cand
pt_hi   .byte >pt_stock,>pt_garl,>pt_cand

cio_close1
        ldx #$10
        lda #12
        sta ICCOM,x
        jmp CIOV

; open #1 with mode A on D:FIRECLAS.CFG; C set on error
cio_open1
        pha
        jsr cio_close1
        ldx #$10
        lda #3
        sta ICCOM,x
        lda #<fname
        sta ICBAL,x
        lda #>fname
        sta ICBAL+1,x
        pla
        sta ICAX1,x
        lda #0
        sta ICAX2,x
        jsr CIOV
        cpy #128
        rts

; read 9 bytes into cfgbuf, use them if they look right
cfg_load
        lda #4
        jsr cio_open1
        bcs cl_x
        ldx #$10
        lda #7                  ; get characters
        sta ICCOM,x
        lda #<cfgbuf
        sta ICBAL,x
        lda #>cfgbuf
        sta ICBAL+1,x
        lda #CFG_LEN
        sta ICBLL,x
        lda #0
        sta ICBLL+1,x
        jsr CIOV
        cpy #128
        bcs cl_x
        lda cfgbuf
        cmp #'C'
        bne cl_x
        lda cfgbuf+1
        cmp #1
        bne cl_x
        ldx #6                  ; every value in range?
@       lda cfgbuf+2,x
        cmp cfgmax,x
        bcs cl_x
        dex
        bpl @-
        ldx #6
@       lda cfgbuf+2,x
        sta cfg+2,x
        dex
        bpl @-
cl_x    jmp cio_close1

; write cfg; msgstat = 1 saved / 2 failed.  SIO borrows POKEY (AUDCTL,
; channels 3+4), so the music's setup is put back afterwards.
cfg_save
        lda mus_on              ; music and crackle quiet during the save
        pha
        lda crk_on
        pha
        lda #0
        sta mus_on
        sta crk_on
        jsr waitvbl
        jsr silence
        lda #0
        sta AUDC4
        lda #8
        jsr cio_open1
        bcs cs_bad
        ldx #$10
        lda #11                 ; put characters
        sta ICCOM,x
        lda #<cfg
        sta ICBAL,x
        lda #>cfg
        sta ICBAL+1,x
        lda #CFG_LEN
        sta ICBLL,x
        lda #0
        sta ICBLL+1,x
        jsr CIOV
        cpy #128
        bcs cs_bad
        jsr cio_close1
        cpy #128
        bcs cs_bad2
        lda #1
        bne cs_x
cs_bad  jsr cio_close1
cs_bad2 lda #2
cs_x    sta msgstat
        lda #$51
        sta AUDCTL
        jsr silence
        pla
        sta crk_on
        pla
        sta mus_on
        rts

; ======================================================================
;  Settings page: 13 lines of ANTIC text (narrow, 32 columns) over the
;  live firebox band (menu_dli switches to GTIA 10 between them)
; ======================================================================
check_select
        lda CONSOL
        and #2
        cmp prev_consol
        sta prev_consol
        beq cs_none
        cmp #0                  ; just pressed?
        bne cs_none
        lda menu_open
        bne menu_close
        jmp menu_openp
cs_none rts

menu_openp
        lda #0
        sta msgstat
        lda #$FF
        sta CH
        jsr menu_draw
        jsr waitvbl             ; switch display list and DLI together
        lda #<MENU_DL
        sta SDLSTL
        lda #>MENU_DL
        sta SDLSTL+1
        lda #1
        sta menu_open
        lda #0
        sta GPRIOR
        sta COLOR4
        lda #$0E                ; text: bright
        sta COLOR1
        lda #$22                ; panel: dark warm brown
        sta COLOR2
        lda #$3D                ; narrow playfield, PMG, DL
        sta SDMCTL
        rts

menu_close
        jsr waitvbl
        lda #<DLADR
        sta SDLSTL
        lda #>DLADR
        sta SDLSTL+1
        lda #0
        sta menu_open
        lda #TOP_BK
        sta COLOR4
        lda #TOP_PF0
        sta COLOR0
        lda #TOP_PF1
        sta COLOR1
        lda #TOP_PF2
        sta COLOR2
        lda #TOP_PRIOR
        sta GPRIOR
        lda #$3E
        sta SDMCTL
        lda #$FF
        sta CH
        rts

menu_tick
        lda CH
        cmp #$FF
        beq mt_joy
        ldx #$FF
        stx CH
        and #$3F                ; ignore Ctrl/Shift
        cmp #$0E                ; up (-)
        beq mt_up
        cmp #$0F                ; down (=)
        beq mt_dn
        cmp #$06                ; left (+)
        beq mt_lf
        cmp #$07                ; right (*)
        beq mt_rt
        cmp #$0C                ; Return
        beq mt_rt
        cmp #$21                ; Space
        beq mt_rt
        cmp #$1C                ; Esc closes
        beq menu_close
        rts
mt_joy  lda STRIG0              ; fire button: same as Return
        cmp prev_trig
        sta prev_trig
        beq mt_st
        cmp #0
        beq mt_rt
mt_st   lda STICK0
        cmp prev_stick
        sta prev_stick
        beq mt_x
        cmp #14
        beq mt_up
        cmp #13
        beq mt_dn
        cmp #11
        beq mt_lf
        cmp #7
        beq mt_rt
mt_x    rts
mt_up   dec cur
        bpl mt_d
        lda #7
        sta cur
        bne mt_d
mt_dn   inc cur
        lda cur
        cmp #8
        bcc mt_d
        lda #0
        sta cur
mt_d    jmp menu_draw
mt_lf   lda #$FF
        bne mt_ch
mt_rt   lda #1
mt_ch   ldx cur
        cpx #7
        bne @+
        jsr cfg_save            ; last line: save
        jmp menu_draw
@       clc                     ; value += A, wrapped to 0..max-1
        adc c_fsize,x
        bpl @+
        lda cfgmax,x
        sec
        sbc #1
@       cmp cfgmax,x
        bcc @+
        lda #0
@       sta c_fsize,x
        lda #0
        sta msgstat
        txa                     ; apply that setting
        asl
        tax
        lda apply_tab+1,x
        pha
        lda apply_tab,x
        pha
        rts                     ; -> handler
apply_tab .word ap_size-1, ap_music-1, ap_crack-1, menu_draw-1
        .word ap_deco-1, ap_deco-1, ap_deco-1
ap_size lda c_fsize
        jsr setsize
        jmp menu_draw
ap_music lda c_music
        beq @+
        sta m_last
@       jsr apply_music
        jmp menu_draw
ap_crack lda c_crack
        sta crk_on
        jmp menu_draw
ap_deco jsr deco_apply
        jmp menu_draw

; build the 13x32 text screen: template, values, highlight bar
menu_draw
        ldx #0
@       lda mtext,x
        sta MENU_SCR,x
        lda mtext+$100,x
        sta MENU_SCR+$100,x
        inx
        bne @-
        lda #0                  ; item index
        sta t2
md_l    ldx t2
        lda vt_lo,x             ; value text for c_fsize+item
        sta rp
        lda vt_hi,x
        sta rp+1
        lda c_fsize,x
        asl
        asl
        asl
        tay                     ; value * 8
        lda mline_lo+2,x        ; screen line for this item, column 22
        clc
        adc #22
        sta wp
        lda mline_hi+2,x
        adc #0
        sta wp+1
        ldx #8
        sty t3
@       ldy t3
        lda (rp),y
        ldy #0
        sta (wp),y
        inc t3
        inc wp
        dex
        bne @-
        inc t2
        lda t2
        cmp #8
        bne md_l
        ldx cur                 ; inverse bar on the current line
        lda mline_lo+2,x
        sta wp
        lda mline_hi+2,x
        sta wp+1
        ldy #31
@       lda (wp),y
        eor #$80
        sta (wp),y
        dey
        bpl @-
        rts

mline_lo
        .byte <(MENU_SCR+0*32),<(MENU_SCR+1*32),<(MENU_SCR+2*32),<(MENU_SCR+3*32)
        .byte <(MENU_SCR+4*32),<(MENU_SCR+5*32),<(MENU_SCR+6*32),<(MENU_SCR+7*32)
        .byte <(MENU_SCR+8*32),<(MENU_SCR+9*32)
mline_hi
        .byte >(MENU_SCR+0*32),>(MENU_SCR+1*32),>(MENU_SCR+2*32),>(MENU_SCR+3*32)
        .byte >(MENU_SCR+4*32),>(MENU_SCR+5*32),>(MENU_SCR+6*32),>(MENU_SCR+7*32)
        .byte >(MENU_SCR+8*32),>(MENU_SCR+9*32)
vt_lo   .byte <vt_size,<vt_music,<vt_onoff,<vt_onoff,<vt_onoff,<vt_onoff,<vt_onoff,<vt_save
vt_hi   .byte >vt_size,>vt_music,>vt_onoff,>vt_onoff,>vt_onoff,>vt_onoff,>vt_onoff,>vt_save
vt_size  .sb 'Small   Medium  Roaring '
vt_music .sb 'Off     In orderShuffle '
vt_onoff .sb 'Off     On      '
vt_save  .sb '        Saved   Failed  '

; 13 x 32 template (screen codes), padded to 512 bytes
mtext   .sb '  Fireplace Classic  Settings   '
        .sb '                                '
        .sb '  Fire size                     '
        .sb '  Music                         '
        .sb '  Crackle                       '
        .sb '  Snow                          '
        .sb '  Stockings                     '
        .sb '  Garland                       '
        .sb '  Candles                       '
        .sb '  Save settings                 '
        .sb '                                '
        .sb '  Up/Down: choose  Left/Right:  '
        .sb '  change   SELECT or ESC: close '
        .sb '                                '
        .sb '                                '
        .sb '                                '
