# Minimal stand-in for Capture's SWIG DBO API, enough to exercise capture_api.tcl.
set ::obj_n 0
set ::cs_n 0
proc DboTclHelper_sMakeCString {{s ""}} { set n mockcs[incr ::cs_n]; set ::CS($n) $s; return $n }
proc DboTclHelper_sGetConstCharPtr {cs} { return $::CS($cs) }
proc DboState {} { return st_ok }
proc st_ok {m} { expr {$m eq "OK" ? 1 : 0} }
proc st_end {m} { expr {$m eq "OK" ? 0 : 1} }
proc DboSession {args} {}
proc DboViewToDboSchematic {v} { return $v }
proc DboPartInstToDboPlacedInst {i} { return $i }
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
foreach m {NextView NextPage NextPartInst NextPin NextNet NextDesign} {
    interp alias {} m_iter_$m {} m_iter_next
}
proc iter {items} { newobj iter items $items pos 0 }

proc m_session_NewDesignsIter {self st} { iter [list $::design] }
proc m_session_SaveDesign {self d} { set ::saved 1; return st_ok }
proc m_design_GetName {self cs} { setcs $cs "C:/work/demo.dsn" }
proc m_design_NewViewsIter {self st kind} { iter $::O($self,schematics) }
proc m_design_MarkModified {self} {}
proc m_sch_GetName {self cs} { setcs $cs $::O($self,name) }
proc m_sch_NewPagesIter {self st} { iter $::O($self,pages) }
proc m_page_GetName {self cs} { setcs $cs $::O($self,name) }
proc m_page_NewPartInstsIter {self st} { iter $::O($self,insts) }
proc m_page_NewNetsIter {self st} { iter $::O($self,nets) }
proc m_net_GetNetName {self cs} { setcs $cs $::O($self,name) }
proc m_inst_GetReferenceDesignator {self cs} { setcs $cs $::O($self,ref) }
proc m_inst_GetSourceLibName {self cs} { setcs $cs "C:/lib/discrete.olb" }
proc m_inst_NewPinsIter {self st} { iter $::O($self,pins) }
proc m_inst_GetEffectivePropStringValue {self name val} {
    set k $::CS($name)
    if {![info exists ::O($self,prop,$k)]} { return st_end }
    setcs $val $::O($self,prop,$k)
    return st_ok
}
proc m_inst_SetEffectivePropStringValue {self name val} {
    set ::O($self,prop,$::CS($name)) $::CS($val)
    return st_ok
}
proc m_pin_GetPinNumber {self cs} { setcs $cs $::O($self,num) }
proc m_pin_GetPinName {self cs} { setcs $cs $::O($self,pname) }
proc m_pin_GetNet {self st} { return $::O($self,net) }

# ---- demo design: U1 (2 pins) and R1 on PAGE1, C1 on PAGE2
set gnd [newobj net name GND]
set vcc [newobj net name VCC]
set gnd2 [newobj net name GND]
proc mkinst {ref value fp pins} {
    set i [newobj inst ref $ref pins $pins]
    set ::O($i,prop,Value) $value
    set ::O($i,prop,PCB\ Footprint) $fp
    set ::O($i,prop,Part\ Reference) $ref
    return $i
}
set u1 [mkinst U1 74HC00 SO14 [list [newobj pin num 7 pname GND net $gnd] [newobj pin num 14 pname VCC net $vcc]]]
set r1 [mkinst R1 10k 0805 [list [newobj pin num 1 pname 1 net $vcc] [newobj pin num 2 pname 2 net NULL]]]
set c1 [mkinst C1 100n 0603 [list [newobj pin num 1 pname 1 net $gnd2]]]
set p1 [newobj page name PAGE1 insts [list $u1 $r1] nets [list $gnd $vcc]]
set p2 [newobj page name PAGE2 insts [list $c1] nets [list $gnd2]]
set sch [newobj sch name SCHEMATIC1 pages [list $p1 $p2]]
set ::design [newobj design schematics [list $sch]]
interp alias {} sess {} dispatch sess
set ::O(sess,type) session
set ::DboSession_s_pDboSession sess
proc GetActivePMDesign {} { return $::design }
proc Menu {path} { return "menu:$path" }
