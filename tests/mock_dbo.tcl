# Minimal stand-in for Capture's SWIG DBO API and the UI-level Tcl commands,
# enough to exercise capture_api.tcl and the placement tools.
#
# It encodes the API *as this project assumes it*; docs/manual-test.md lists
# what has to be confirmed on a real Capture installation.
set ::obj_n 0
set ::cs_n 0
set ::mock_ui_scale 0.01   ;# UI commands take inches, the database uses 1/100 inch
set ::mock_options {}
set ::mock_evals 0
set ::mock_dsn_path "C:/work/demo.dsn"

proc DboTclHelper_sMakeCString {{s ""}} { set n mockcs[incr ::cs_n]; set ::CS($n) $s; return $n }
proc DboTclHelper_sGetConstCharPtr {cs} { return $::CS($cs) }
proc DboTclHelper_sMakeCPoint {x y} { return [list PT $x $y] }
proc DboTclHelper_sGetCPointX {p} { return [lindex $p 1] }
proc DboTclHelper_sGetCPointY {p} { return [lindex $p 2] }
proc DboTclHelper_sGetCRectLeft {r} { return [lindex $r 1] }
proc DboTclHelper_sGetCRectTop {r} { return [lindex $r 2] }
proc DboTclHelper_sGetCRectRight {r} { return [lindex $r 3] }
proc DboTclHelper_sGetCRectBottom {r} { return [lindex $r 4] }
proc DboTclHelper_sGetCSizeCX {s} { return [lindex $s 1] }
proc DboTclHelper_sGetCSizeCY {s} { return [lindex $s 2] }
proc DboTclHelper_sEvalPage {page} { incr ::mock_evals }
proc DboState {} { return st_ok }
proc st_ok {m} { expr {$m eq "OK" ? 1 : 0} }
proc st_end {m} { expr {$m eq "OK" ? 0 : 1} }
proc DboSession {args} {}
proc DboViewToDboSchematic {v} { return $v }
proc DboPartInstToDboPlacedInst {i} { return $i }
proc SetOptionBool {name value} { lappend ::mock_options $name $value }
set ::IterDefs_SCHEMATICS 1

proc newobj {type args} {
    set n mockobj[incr ::obj_n]
    set ::O($n,type) $type
    foreach {k v} $args { set ::O($n,$k) $v }
    interp alias {} $n {} dispatch $n
    return $n
}
proc dispatch {self method args} {
    set cmd m_$::O($self,type)_$method
    if {[info commands $cmd] eq ""} {
        set ms {}
        foreach c [info commands m_$::O($self,type)_*] { lappend ms [lindex [split $c _] end] }
        error "bad method \"$method\": must be [join [lsort $ms] {, }]"
    }
    eval [linsert $args 0 $cmd $self]
}
proc setcs {cs v} { set ::CS($cs) $v }

proc m_iter_next {self args} {
    set i $::O($self,pos)
    incr ::O($self,pos)
    set item [lindex $::O($self,items) $i]
    if {$item eq ""} { return NULL }
    return $item
}
foreach m {NextView NextPage NextPartInst NextPin NextNet NextDesign NextWire NextAlias NextGlobal NextDisplayProp} {
    interp alias {} m_iter_$m {} m_iter_next
}
proc iter {items} { newobj iter items $items pos 0 }

# ---- shapes: body rectangle and pins {number name hotX hotY startX startY}, relative to the origin
set ::SHAPE(2pin) {body {0 -5 40 5} pins {{1 1 -10 0 0 0} {2 2 50 0 40 0}}}
set ::SHAPE(ic)   {body {0 0 60 80} pins {{7 GND -10 60 0 60} {14 VCC 70 10 60 10}}}
array set ::LIBPARTS {R {2pin R} C {2pin C} CRYSTAL {2pin Y}}

proc xform {inst px py} {
    if {$::O($inst,mirror)} { set px [expr {-$px}] }
    for {set k 0} {$k < $::O($inst,rot)} {incr k} {
        set t $px; set px [expr {-$py}]; set py $t
    }
    return [list $px $py]
}

# ---- session / design / schematic / page -----------------------------------
proc m_session_NewDesignsIter {self st} { iter [list $::design] }
proc m_session_SaveDesign {self d} { set ::saved 1; return st_ok }
proc m_design_GetName {self cs} { setcs $cs $::mock_dsn_path }
proc m_design_NewViewsIter {self st kind} { iter $::O($self,schematics) }
proc m_design_MarkModified {self} {}
proc m_sch_GetName {self cs} { setcs $cs $::O($self,name) }
proc m_sch_NewPagesIter {self st} { iter $::O($self,pages) }
proc m_page_GetName {self cs} { setcs $cs $::O($self,name) }
proc m_page_NewPartInstsIter {self st} { iter $::O($self,insts) }
proc m_page_NewNetsIter {self st} { iter $::O($self,nets) }
proc m_page_NewWiresIter {self st} { iter $::O($self,wires) }
proc m_page_NewGlobalsIter {self st} { iter {} }
proc m_page_GetPageSize {self args} { return {SIZE 1100 850} }
proc m_page_MarkModified {self} {}
proc m_page_DeletePartInst {self inst} {
    set i [lsearch -exact $::O($self,insts) $inst]
    if {$i < 0} { error "not on this page" }
    set ::O($self,insts) [lreplace $::O($self,insts) $i $i]
}
proc m_net_GetNetName {self cs} { setcs $cs $::O($self,name) }

# ---- wires and aliases ---------------------------------------------------------
proc m_wire_GetStartPoint {self args} { return [list PT $::O($self,x1) $::O($self,y1)] }
proc m_wire_GetEndPoint {self args} { return [list PT $::O($self,x2) $::O($self,y2)] }
proc m_wire_NewAliasesIter {self st} { iter $::O($self,aliases) }
proc m_wire_GetNet {self args} { return NULL }
proc m_alias_GetName {self cs} { setcs $cs $::O($self,name) }
proc m_alias_GetLocation {self args} { return [list PT $::O($self,x) $::O($self,y)] }

# ---- part instances -------------------------------------------------------------
proc m_inst_GetReferenceDesignator {self cs} { setcs $cs $::O($self,ref) }
proc m_inst_GetSourceLibName {self cs} { setcs $cs $::O($self,lib) }
proc m_inst_GetSourcePackageName {self cs} { setcs $cs $::O($self,part) }
proc m_inst_NewPinsIter {self st} { iter $::O($self,pins) }
proc m_inst_GetEffectivePropStringValue {self name val} {
    set k $::CS($name)
    if {![info exists ::O($self,prop,$k)]} { return st_end }
    setcs $val $::O($self,prop,$k)
    return st_ok
}
proc m_inst_SetEffectivePropStringValue {self name val} {
    set k $::CS($name)
    if {$k eq "Locked"} { error "property is read-only" }
    set ::O($self,prop,$k) $::CS($val)
    if {$k eq "Part Reference"} { set ::O($self,ref) $::CS($val) }
    return st_ok
}
proc m_inst_GetLocation {self args} { return [list PT $::O($self,x) $::O($self,y)] }
proc m_inst_GetRotation {self args} { return $::O($self,rot) }
proc m_inst_GetMirror {self args} { return $::O($self,mirror) }
proc m_inst_SetRotation {self n} { set ::O($self,rot) [expr {$n % 4}] }
proc m_inst_SetMirror {self b} { set ::O($self,mirror) [expr {[string is true $b] ? 1 : 0}] }
proc m_inst_SetLocation {self pt} { set ::O($self,x) [lindex $pt 1]; set ::O($self,y) [lindex $pt 2] }
proc m_inst_GetBoundingBox {self args} {
    foreach {l t r b} [dict_get $::SHAPE($::O($self,shape)) body] break
    set xs {}; set ys {}
    foreach {px py} [list $l $t $r $t $l $b $r $b] {
        foreach {qx qy} [xform $self $px $py] break
        lappend xs [expr {$qx + $::O($self,x)}]; lappend ys [expr {$qy + $::O($self,y)}]
    }
    set xs [lsort -real $xs]; set ys [lsort -real $ys]
    return [list RECT [lindex $xs 0] [lindex $ys 0] [lindex $xs end] [lindex $ys end]]
}
proc m_inst_NewDisplayPropsIter {self st} {
    iter [list [newobj dprop name "Part Reference" rx 0 ry -25] [newobj dprop name Value rx 0 ry -15]]
}
proc m_dprop_GetName {self cs} { setcs $cs $::O($self,name) }
proc m_dprop_GetLocation {self args} { return [list PT $::O($self,rx) $::O($self,ry)] }

proc m_pin_GetPinNumber {self cs} { setcs $cs $::O($self,num) }
proc m_pin_GetPinName {self cs} { setcs $cs $::O($self,pname) }
proc m_pin_GetNet {self st} { return $::O($self,net) }
proc m_pin_GetIsNoConnect {self args} { return 0 }
proc m_pin_GetOffsetHotSpot {self args} { return [concat PT [xform $::O($self,owner) $::O($self,hx) $::O($self,hy)]] }
proc m_pin_GetOffsetStartPoint {self args} { return [concat PT [xform $::O($self,owner) $::O($self,sx) $::O($self,sy)]] }

proc dict_get {l key} { foreach {k v} $l { if {$k eq $key} { return $v } }; return "" }

proc mkinst {ref value fp shape lib part {nets {}}} {
    set i [newobj inst ref $ref shape $shape lib $lib part $part x 0 y 0 rot 0 mirror 0 pins {}]
    set ::O($i,prop,Value) $value
    set ::O($i,prop,PCB\ Footprint) $fp
    set ::O($i,prop,Part\ Reference) $ref
    set pins {}
    set k 0
    foreach p [dict_get $::SHAPE($shape) pins] {
        foreach {num name hx hy sx sy} $p break
        set net [lindex $nets $k]
        if {$net eq ""} { set net NULL }
        lappend pins [newobj pin num $num pname $name net $net owner $i hx $hx hy $hy sx $sx sy $sy]
        incr k
    }
    set ::O($i,pins) $pins
    return $i
}
proc at {inst x y} { set ::O($inst,x) $x; set ::O($inst,y) $y; return $inst }

# ---- demo design: U1 and R1 on PAGE1, C1 on PAGE2 ---------------------------
set gnd [newobj net name GND]
set vcc [newobj net name VCC]
set gnd2 [newobj net name GND]
set u1 [at [mkinst U1 74HC00 SO14 ic C:/lib/74xx.olb 74HC00 [list $gnd $vcc]] 100 100]
set r1 [at [mkinst R1 10k 0805 2pin C:/lib/DISCRETE.OLB R [list $vcc NULL]] 300 100]
set c1 [at [mkinst C1 100n 0603 2pin C:/lib/DISCRETE.OLB C [list $gnd2]] 100 100]
set p1 [newobj page name PAGE1 insts [list $u1 $r1] nets [list $gnd $vcc] wires {}]
set p2 [newobj page name PAGE2 insts [list $c1] nets [list $gnd2] wires {}]
set sch [newobj sch name SCHEMATIC1 pages [list $p1 $p2]]
set ::design [newobj design schematics [list $sch]]
interp alias {} sess {} dispatch sess
set ::O(sess,type) session
set ::DboSession_s_pDboSession sess
proc GetActivePMDesign {} { return $::design }
proc Menu {path} { return "menu:$path" }

# ---- UI-level commands (act on the page open in the editor) ---------------------
set ::mock_active_page $p1
proc u2d {v} { return [expr {round($v / $::mock_ui_scale)}] }
proc OPage {sch page} {
    foreach s $::O($::design,schematics) {
        foreach p $::O($s,pages) {
            if {[string equal -nocase $::O($s,name) $sch] && [string equal -nocase $::O($p,name) $page]} {
                set ::mock_active_page $p
                return
            }
        }
    }
    error "OPage: no page $sch/$page"
}
proc PlacePart {x y lib part device mirror} {
    if {![string match -nocase *DISCRETE.OLB $lib]} { error "PlacePart: cannot open library $lib" }
    if {![info exists ::LIBPARTS($part)]} { error "PlacePart: part $part not in $lib" }
    foreach {shape prefix} $::LIBPARTS($part) break
    set i [at [mkinst "$prefix?" $part "" $shape $lib $part] [u2d $x] [u2d $y]]
    lappend ::O($::mock_active_page,insts) $i
    return
}
proc PlaceWire {x1 y1 x2 y2} {
    lappend ::O($::mock_active_page,wires) [newobj wire x1 [u2d $x1] y1 [u2d $y1] x2 [u2d $x2] y2 [u2d $y2] aliases {}]
    return
}
proc PlaceNetAlias {x y name} {
    set x [u2d $x]; set y [u2d $y]
    foreach w $::O($::mock_active_page,wires) {
        set x1 $::O($w,x1); set x2 $::O($w,x2); set y1 $::O($w,y1); set y2 $::O($w,y2)
        if {$x >= min($x1,$x2) && $x <= max($x1,$x2) && $y >= min($y1,$y2) && $y <= max($y1,$y2)} {
            lappend ::O($w,aliases) [newobj alias name $name x $x y $y]
            return
        }
    }
    error "PlaceNetAlias: no wire at ($x, $y)"
}
