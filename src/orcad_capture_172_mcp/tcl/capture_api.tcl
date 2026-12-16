# capture_api.tcl -- OrCAD Capture DBO helpers used by the MCP server.
#
# Pushed into Capture over the MCP bridge on first use (the bridge itself is
# installed in capAutoLoad), so this file always matches the Python package.
# Every proc returns JSON (see ::mcpjson in mcp_bridge_server.tcl).
#
# Written against the Capture TCL/DBO API (16.6 / 17.2, Tcl 8.4). Calls whose
# name differs between releases are tried in order via ::mcpcap::tryStr.

namespace eval ::mcpcap {
    variable apiVersion "@API_VERSION@"
}

# ---------------------------------------------------------------- basics ----

proc ::mcpcap::isNull {obj} {
    return [expr {$obj eq "" || $obj eq "NULL"}]
}

proc ::mcpcap::cstr {{s ""}} {
    return [DboTclHelper_sMakeCString $s]
}

proc ::mcpcap::str {cs} {
    return [DboTclHelper_sGetConstCharPtr $cs]
}

# Call "$obj <method> $cstring" for each candidate method; return the first
# string obtained.
proc ::mcpcap::tryStr {obj methods {default ""}} {
    foreach m $methods {
        set cs [::mcpcap::cstr]
        if {![catch {$obj $m $cs}]} {
            return [::mcpcap::str $cs]
        }
    }
    return $default
}

proc ::mcpcap::session {} {
    set s $::DboSession_s_pDboSession
    catch {DboSession -this $s}
    return $s
}

proc ::mcpcap::activeDesign {} {
    set d ""
    catch {set d [GetActivePMDesign]}
    if {[::mcpcap::isNull $d]} {
        error "No active design: open a project in Capture and select it in the Project Manager"
    }
    return $d
}

proc ::mcpcap::prop {obj name} {
    set v [::mcpcap::cstr]
    if {[catch {$obj GetEffectivePropStringValue [::mcpcap::cstr $name] $v}]} {
        return ""
    }
    return [::mcpcap::str $v]
}

# ------------------------------------------------------------- iteration ----

proc ::mcpcap::schematics {design} {
    set st [DboState]
    set out {}
    set it [$design NewViewsIter $st $::IterDefs_SCHEMATICS]
    set v [$it NextView $st]
    while {![::mcpcap::isNull $v]} {
        lappend out [DboViewToDboSchematic $v]
        set v [$it NextView $st]
    }
    catch {delete_DboLibViewsIter $it}
    return $out
}

proc ::mcpcap::pages {schematic} {
    set st [DboState]
    set out {}
    set it [$schematic NewPagesIter $st]
    set p [$it NextPage $st]
    while {![::mcpcap::isNull $p]} {
        lappend out $p
        set p [$it NextPage $st]
    }
    catch {delete_DboSchematicPagesIter $it}
    return $out
}

proc ::mcpcap::partInsts {page} {
    set st [DboState]
    set out {}
    set it [$page NewPartInstsIter $st]
    set i [$it NextPartInst $st]
    while {![::mcpcap::isNull $i]} {
        set placed $i
        catch {set placed [DboPartInstToDboPlacedInst $i]}
        if {![::mcpcap::isNull $placed]} { lappend out $placed }
        set i [$it NextPartInst $st]
    }
    catch {delete_DboPagePartInstsIter $it}
    return $out
}

proc ::mcpcap::pins {inst} {
    set st [DboState]
    set out {}
    set it [$inst NewPinsIter $st]
    set p [$it NextPin $st]
    while {![::mcpcap::isNull $p]} {
        lappend out $p
        set p [$it NextPin $st]
    }
    catch {delete_DboPartInstPinsIter $it}
    return $out
}

proc ::mcpcap::pageNets {page} {
    set st [DboState]
    set out {}
    set it [$page NewNetsIter $st]
    set n [$it NextNet $st]
    while {![::mcpcap::isNull $n]} {
        lappend out $n
        set n [$it NextNet $st]
    }
    catch {delete_DboPageNetsIter $it}
    return $out
}

# Visit every placed part: returns a flat list {schName pageName inst ...}
proc ::mcpcap::allInsts {design {schFilter ""} {pageFilter ""}} {
    set out {}
    foreach sch [::mcpcap::schematics $design] {
        set sName [::mcpcap::tryStr $sch {GetName}]
        if {$schFilter ne "" && ![string match -nocase $schFilter $sName]} { continue }
        foreach page [::mcpcap::pages $sch] {
            set pName [::mcpcap::tryStr $page {GetName}]
            if {$pageFilter ne "" && ![string match -nocase $pageFilter $pName]} { continue }
            foreach inst [::mcpcap::partInsts $page] {
                lappend out $sName $pName $inst
            }
        }
    }
    return $out
}

proc ::mcpcap::refOf {inst} {
    set r [::mcpcap::tryStr $inst {GetReferenceDesignator GetReference}]
    if {$r eq ""} { set r [::mcpcap::prop $inst "Part Reference"] }
    return $r
}

proc ::mcpcap::findInst {design ref} {
    foreach {s p inst} [::mcpcap::allInsts $design] {
        if {[string equal -nocase [::mcpcap::refOf $inst] $ref]} {
            return [list $s $p $inst]
        }
    }
    error "part '$ref' not found in the active design"
}

proc ::mcpcap::effectiveProps {obj} {
    set pairs {}
    set ok [expr {![catch {
        set st [DboState]
        set it [$obj NewEffectivePropsIter $st]
        set name [::mcpcap::cstr]; set val [::mcpcap::cstr]
        set type [DboTclHelper_sMakeDboValueType]
        set editable [DboTclHelper_sMakeInt]
        set st [$it NextEffectiveProp $name $val $type $editable]
        while {[$st OK] == 1} {
            lappend pairs [::mcpcap::str $name] [::mcpjson::str [::mcpcap::str $val]]
            set st [$it NextEffectiveProp $name $val $type $editable]
        }
        catch {delete_DboEffectivePropsIter $it}
    }]}]
    if {!$ok || [llength $pairs] == 0} {
        set pairs {}
        foreach n {"Part Reference" "Value" "PCB Footprint" "Source Library" "Source Package"} {
            lappend pairs $n [::mcpjson::str [::mcpcap::prop $obj $n]]
        }
    }
    return [::mcpjson::obj $pairs]
}

proc ::mcpcap::partJson {sName pName inst} {
    return [::mcpjson::obj [list \
        ref       [::mcpjson::str [::mcpcap::refOf $inst]] \
        value     [::mcpjson::str [::mcpcap::prop $inst "Value"]] \
        footprint [::mcpjson::str [::mcpcap::prop $inst "PCB Footprint"]] \
        source_part [::mcpjson::str [::mcpcap::tryStr $inst {GetSourcePackageName GetCellName}]] \
        source_lib  [::mcpjson::str [::mcpcap::tryStr $inst {GetSourceLibName}]] \
        schematic [::mcpjson::str $sName] \
        page      [::mcpjson::str $pName]]]
}

proc ::mcpcap::netOfPin {pin} {
    set st [DboState]
    set net ""
    if {[catch {set net [$pin GetNet $st]}] || [::mcpcap::isNull $net]} { return "" }
    return [::mcpcap::tryStr $net {GetNetName GetName}]
}

# ------------------------------------------------------------ public API ----

proc ::mcpcap::version {} {
    variable apiVersion
    return $apiVersion
}

proc ::mcpcap::status {} {
    set design ""
    set dName ""
    if {![catch {::mcpcap::activeDesign} d]} {
        set dName [::mcpcap::tryStr $d {GetName}]
    }
    return [::mcpjson::obj [list \
        api_version   [::mcpjson::str $::mcpcap::apiVersion] \
        tcl_version   [::mcpjson::str [info patchlevel]] \
        executable    [::mcpjson::str [info nameofexecutable]] \
        active_design [::mcpjson::str $dName]]]
}

proc ::mcpcap::listDesigns {} {
    set st [DboState]
    set out {}
    set s [::mcpcap::session]
    if {[catch {set it [$s NewDesignsIter $st]}]} {
        set d [::mcpcap::activeDesign]
        return [::mcpjson::strarr [list [::mcpcap::tryStr $d {GetName}]]]
    }
    set d [$it NextDesign $st]
    while {![::mcpcap::isNull $d]} {
        lappend out [::mcpcap::tryStr $d {GetName}]
        set d [$it NextDesign $st]
    }
    catch {delete_DboSessionDesignsIter $it}
    return [::mcpjson::strarr $out]
}

proc ::mcpcap::listPages {} {
    set out {}
    foreach sch [::mcpcap::schematics [::mcpcap::activeDesign]] {
        set names {}
        foreach page [::mcpcap::pages $sch] {
            lappend names [::mcpcap::tryStr $page {GetName}]
        }
        lappend out [::mcpjson::obj [list \
            schematic [::mcpjson::str [::mcpcap::tryStr $sch {GetName}]] \
            pages [::mcpjson::strarr $names]]]
    }
    return [::mcpjson::arr $out]
}

proc ::mcpcap::listParts {{schFilter ""} {pageFilter ""} {refFilter ""}} {
    set out {}
    foreach {s p inst} [::mcpcap::allInsts [::mcpcap::activeDesign] $schFilter $pageFilter] {
        if {$refFilter ne "" && ![string match -nocase $refFilter [::mcpcap::refOf $inst]]} { continue }
        lappend out [::mcpcap::partJson $s $p $inst]
    }
    return [::mcpjson::arr $out]
}

proc ::mcpcap::getPart {ref} {
    foreach {s p inst} [::mcpcap::findInst [::mcpcap::activeDesign] $ref] break
    set pinJson {}
    foreach pin [::mcpcap::pins $inst] {
        lappend pinJson [::mcpjson::obj [list \
            number [::mcpjson::str [::mcpcap::tryStr $pin {GetPinNumber}]] \
            name   [::mcpjson::str [::mcpcap::tryStr $pin {GetPinName GetName}]] \
            net    [::mcpjson::str [::mcpcap::netOfPin $pin]]]]
    }
    return [::mcpjson::obj [list \
        part [::mcpcap::partJson $s $p $inst] \
        properties [::mcpcap::effectiveProps $inst] \
        pins [::mcpjson::arr $pinJson]]]
}

proc ::mcpcap::setPartProp {ref name value} {
    set design [::mcpcap::activeDesign]
    foreach {s p inst} [::mcpcap::findInst $design $ref] break
    set st [$inst SetEffectivePropStringValue [::mcpcap::cstr $name] [::mcpcap::cstr $value]]
    if {[catch {$st Failed} failed] == 0 && $failed == 1} {
        error "Capture refused to set '$name' on $ref"
    }
    catch {$design MarkModified}
    return [::mcpjson::obj [list ref [::mcpjson::str $ref] property [::mcpjson::str $name] \
        value [::mcpjson::str [::mcpcap::prop $inst $name]]]]
}

# Page-level connectivity: net name -> list of "REF.PIN". Net names are the
# names visible on each page (aliases / off-page connectors make nets with the
# same name connect; hierarchical port renaming is not resolved).
proc ::mcpcap::netlist {} {
    set names {}
    array set conn {}
    foreach {s p inst} [::mcpcap::allInsts [::mcpcap::activeDesign]] {
        set ref [::mcpcap::refOf $inst]
        foreach pin [::mcpcap::pins $inst] {
            set net [::mcpcap::netOfPin $pin]
            if {$net eq ""} { continue }
            set num [::mcpcap::tryStr $pin {GetPinNumber GetPinName}]
            if {![info exists conn($net)]} { lappend names $net; set conn($net) {} }
            if {[lsearch -exact $conn($net) "$ref.$num"] < 0} { lappend conn($net) "$ref.$num" }
        }
    }
    set pairs {}
    foreach n [lsort -dictionary $names] {
        lappend pairs $n [::mcpjson::strarr $conn($n)]
    }
    return [::mcpjson::obj $pairs]
}

proc ::mcpcap::listNets {{pattern ""}} {
    set seen {}
    foreach sch [::mcpcap::schematics [::mcpcap::activeDesign]] {
        foreach page [::mcpcap::pages $sch] {
            foreach net [::mcpcap::pageNets $page] {
                set n [::mcpcap::tryStr $net {GetNetName GetName}]
                if {$n eq ""} { continue }
                if {$pattern ne "" && ![string match -nocase $pattern $n]} { continue }
                if {[lsearch -exact $seen $n] < 0} { lappend seen $n }
            }
        }
    }
    return [::mcpjson::strarr [lsort -dictionary $seen]]
}

proc ::mcpcap::saveDesign {} {
    set design [::mcpcap::activeDesign]
    set s [::mcpcap::session]
    if {[catch {$s SaveDesign $design} err]} {
        if {[catch {Menu "File::Save"} err2]} {
            error "save failed: $err / $err2"
        }
        return [::mcpjson::obj [list saved true method [::mcpjson::str menu]]]
    }
    return [::mcpjson::obj [list saved true method [::mcpjson::str dbo]]]
}

# Methods of a SWIG-wrapped object, parsed from SWIG's "bad method" error.
proc ::mcpcap::describe {obj} {
    catch {$obj __mcp_no_such_method__} msg
    set methods {}
    if {[regexp {must be (.*)$} $msg -> list]} {
        regsub -all {,? or } $list "," list
        foreach m [split $list ,] {
            set m [string trim $m]
            if {$m ne ""} { lappend methods $m }
        }
    }
    return [::mcpjson::obj [list object [::mcpjson::str $obj] \
        methods [::mcpjson::strarr $methods] raw [::mcpjson::str $msg]]]
}

# ======================================================================
# Geometry, placement and editing (v0.2)
#
# Coordinates are Capture database units (1/100 inch). DBO calls whose name
# or signature differs between releases are tried in order; anything that
# cannot be read is reported in a "warnings" list instead of failing.
# ======================================================================

namespace eval ::mcpcap {
    variable offsetsRelative 1
    variable warnings {}
}

proc ::mcpcap::warn {msg} {
    variable warnings
    if {[lsearch -exact $warnings $msg] < 0 && [llength $warnings] < 50} { lappend warnings $msg }
}

proc ::mcpcap::ptXY {pt} {
    return [list [DboTclHelper_sGetCPointX $pt] [DboTclHelper_sGetCPointY $pt]]
}

proc ::mcpcap::rectL {r} {
    return [list [DboTclHelper_sGetCRectLeft $r] [DboTclHelper_sGetCRectTop $r] \
                 [DboTclHelper_sGetCRectRight $r] [DboTclHelper_sGetCRectBottom $r]]
}

# Call "$obj $m \$status" (or "$obj $m") for each candidate; return the raw
# result of the first one that works, or "" .
proc ::mcpcap::tryCall {obj methods} {
    foreach m $methods {
        set st [DboState]
        if {![catch {$obj $m $st} r] && ![::mcpcap::isNull $r]} { return $r }
        if {![catch {$obj $m} r] && ![::mcpcap::isNull $r]} { return $r }
    }
    return ""
}

proc ::mcpcap::tryPt {obj methods} {
    set r [::mcpcap::tryCall $obj $methods]
    if {$r eq ""} { return "" }
    if {[catch {::mcpcap::ptXY $r} xy]} { return "" }
    return $xy
}

proc ::mcpcap::tryBool {obj methods} {
    set r [::mcpcap::tryCall $obj $methods]
    return [expr {$r ne "" && [string is true -strict $r]}]
}

proc ::mcpcap::iter {obj newM nextM} {
    set st [DboState]
    set it [$obj $newM $st]
    set out {}
    set x [$it $nextM $st]
    while {![::mcpcap::isNull $x]} {
        lappend out $x
        set x [$it $nextM $st]
    }
    return $out
}

proc ::mcpcap::evalPage {page} {
    catch {DboTclHelper_sEvalPage $page}
    catch {$page MarkModified}
}

proc ::mcpcap::setOption {name value} {
    if {[catch {SetOptionBool $name $value} err]} { return [::mcpjson::obj [list ok false error [::mcpjson::str $err]]] }
    return [::mcpjson::obj [list ok true]]
}

# ---- lookup -----------------------------------------------------------------

proc ::mcpcap::findPage {schName pageName} {
    set names {}
    foreach sch [::mcpcap::schematics [::mcpcap::activeDesign]] {
        set s [::mcpcap::tryStr $sch {GetName}]
        foreach page [::mcpcap::pages $sch] {
            set p [::mcpcap::tryStr $page {GetName}]
            lappend names "$s/$p"
            if {[string equal -nocase $s $schName] && [string equal -nocase $p $pageName]} {
                return $page
            }
        }
    }
    error "page '$schName/$pageName' not found; pages: [join $names {, }]"
}

proc ::mcpcap::instId {inst} {
    # SWIG pointer strings identify the C++ object (stable while it exists).
    return $inst
}

proc ::mcpcap::index {} {
    set out {}
    foreach {s p inst} [::mcpcap::allInsts [::mcpcap::activeDesign]] {
        lappend out [::mcpjson::obj [list id [::mcpjson::str [::mcpcap::instId $inst]] \
            ref [::mcpjson::str [::mcpcap::refOf $inst]] schematic [::mcpjson::str $s] page [::mcpjson::str $p]]]
    }
    return [::mcpjson::arr $out]
}

# Returns {schName pageName inst page}
proc ::mcpcap::locate {key} {
    foreach sch [::mcpcap::schematics [::mcpcap::activeDesign]] {
        set s [::mcpcap::tryStr $sch {GetName}]
        foreach page [::mcpcap::pages $sch] {
            set p [::mcpcap::tryStr $page {GetName}]
            foreach inst [::mcpcap::partInsts $page] {
                if {$inst eq $key || [string equal -nocase [::mcpcap::refOf $inst] $key]} {
                    return [list $s $p $inst $page]
                }
            }
        }
    }
    error "part '$key' not found in the active design"
}

# ---- geometry -----------------------------------------------------------------

proc ::mcpcap::instXY {inst} {
    set xy [::mcpcap::tryPt $inst {GetLocation}]
    if {$xy eq ""} { ::mcpcap::warn "part location unavailable (GetLocation)"; return {0 0} }
    return $xy
}

proc ::mcpcap::relToAbs {xy origin} {
    variable offsetsRelative
    if {$offsetsRelative} {
        return [list [expr {[lindex $xy 0] + [lindex $origin 0]}] [expr {[lindex $xy 1] + [lindex $origin 1]}]]
    }
    return $xy
}

proc ::mcpcap::pinPoints {pin origin} {
    set hot [::mcpcap::tryPt $pin {GetHotSpot}]
    set start [::mcpcap::tryPt $pin {GetStartPoint}]
    if {$hot eq ""} {
        set hot [::mcpcap::tryPt $pin {GetOffsetHotSpot}]
        if {$hot ne ""} { set hot [::mcpcap::relToAbs $hot $origin] }
    }
    if {$start eq ""} {
        set start [::mcpcap::tryPt $pin {GetOffsetStartPoint}]
        if {$start ne ""} { set start [::mcpcap::relToAbs $start $origin] }
    }
    if {$hot eq ""} { ::mcpcap::warn "pin coordinates unavailable (GetHotSpot / GetOffsetHotSpot)"; set hot $origin }
    if {$start eq ""} { set start $hot }
    return [list $hot $start]
}

proc ::mcpcap::instBBox {inst origin pinPts} {
    set r [::mcpcap::tryCall $inst {GetBoundingBox GetBBox}]
    if {$r ne "" && ![catch {::mcpcap::rectL $r} box]} { return $box }
    ::mcpcap::warn "part bounding box unavailable (GetBoundingBox); estimated from pins"
    set xs [list [lindex $origin 0]]; set ys [list [lindex $origin 1]]
    foreach p $pinPts { lappend xs [lindex $p 0]; lappend ys [lindex $p 1] }
    set xs [lsort -real $xs]; set ys [lsort -real $ys]
    return [list [expr {[lindex $xs 0] - 5}] [expr {[lindex $ys 0] - 5}] [expr {[lindex $xs end] + 5}] [expr {[lindex $ys end] + 5}]]
}

proc ::mcpcap::instGeom {inst} {
    set origin [::mcpcap::instXY $inst]
    set rot [::mcpcap::tryCall $inst {GetRotation}]
    if {![string is integer -strict $rot]} { set rot 0 }
    set mirror [::mcpcap::tryBool $inst {GetMirror IsMirrored}]
    set pinJson {}
    set starts {}
    foreach pin [::mcpcap::pins $inst] {
        foreach {hot start} [::mcpcap::pinPoints $pin $origin] break
        lappend starts $hot
        lappend pinJson [::mcpjson::obj [list \
            number [::mcpjson::str [::mcpcap::tryStr $pin {GetPinNumber}]] \
            name   [::mcpjson::str [::mcpcap::tryStr $pin {GetPinName GetName}]] \
            x [::mcpjson::num [lindex $hot 0]] y [::mcpjson::num [lindex $hot 1]] \
            sx [::mcpjson::num [lindex $start 0]] sy [::mcpjson::num [lindex $start 1]] \
            net [::mcpjson::str [::mcpcap::netOfPin $pin]] \
            nc [::mcpjson::bool [::mcpcap::tryBool $pin {GetIsNoConnect IsNoConnect}]] \
            hidden [::mcpjson::bool [::mcpcap::tryBool $pin {GetIsInvisible IsInvisible}]]]]
    }
    set box [::mcpcap::instBBox $inst $origin $starts]
    set props {}
    if {[catch {
        foreach dp [::mcpcap::iter $inst NewDisplayPropsIter NextDisplayProp] {
            set n [::mcpcap::tryStr $dp {GetName}]
            set xy [::mcpcap::tryPt $dp {GetLocation}]
            if {$xy eq ""} { continue }
            set xy [::mcpcap::relToAbs $xy $origin]
            lappend props [::mcpjson::obj [list name [::mcpjson::str $n] \
                value [::mcpjson::str [::mcpcap::prop $inst $n]] \
                x [::mcpjson::num [lindex $xy 0]] y [::mcpjson::num [lindex $xy 1]]]]
        }
    }]} { ::mcpcap::warn "property text positions unavailable (NewDisplayPropsIter)" }
    return [::mcpjson::obj [list \
        ref [::mcpjson::str [::mcpcap::refOf $inst]] \
        id  [::mcpjson::str [::mcpcap::instId $inst]] \
        lib [::mcpjson::str [::mcpcap::tryStr $inst {GetSourceLibName}]] \
        part [::mcpjson::str [::mcpcap::tryStr $inst {GetSourcePackageName GetCellName}]] \
        value [::mcpjson::str [::mcpcap::prop $inst "Value"]] \
        x [::mcpjson::num [lindex $origin 0]] y [::mcpjson::num [lindex $origin 1]] \
        rotation [::mcpjson::num [expr {($rot % 4) * 90}]] \
        mirror [::mcpjson::bool $mirror] \
        bbox [::mcpjson::arr [list [::mcpjson::num [lindex $box 0]] [::mcpjson::num [lindex $box 1]] [::mcpjson::num [lindex $box 2]] [::mcpjson::num [lindex $box 3]]]] \
        pins [::mcpjson::arr $pinJson] \
        props [::mcpjson::arr $props]]]
}

proc ::mcpcap::partGeometry {key} {
    variable warnings
    set warnings {}
    foreach {s p inst page} [::mcpcap::locate $key] break
    set g [::mcpcap::instGeom $inst]
    return [::mcpjson::obj [list schematic [::mcpjson::str $s] page [::mcpjson::str $p] part $g warnings [::mcpjson::strarr $warnings]]]
}

proc ::mcpcap::symbolsOf {page kind newM nextM} {
    set out {}
    if {[catch {set items [::mcpcap::iter $page $newM $nextM]}]} { return {} }
    foreach o $items {
        set xy [::mcpcap::tryPt $o {GetHotSpot GetLocation}]
        if {$xy eq ""} { continue }
        lappend out [::mcpjson::obj [list kind [::mcpjson::str $kind] \
            name [::mcpjson::str [::mcpcap::tryStr $o {GetName}]] \
            x [::mcpjson::num [lindex $xy 0]] y [::mcpjson::num [lindex $xy 1]]]]
    }
    return $out
}

proc ::mcpcap::pageGeometry {schName pageName} {
    variable warnings
    set warnings {}
    set page [::mcpcap::findPage $schName $pageName]
    set parts {}
    foreach inst [::mcpcap::partInsts $page] {
        if {[catch {lappend parts [::mcpcap::instGeom $inst]} err]} {
            ::mcpcap::warn "skipped a part: $err"
        }
    }
    set wires {}
    if {[catch {set ws [::mcpcap::iter $page NewWiresIter NextWire]} err]} {
        ::mcpcap::warn "wires unavailable (NewWiresIter): $err"
        set ws {}
    }
    set k 0
    foreach w $ws {
        set a [::mcpcap::tryPt $w {GetStartPoint}]
        set b [::mcpcap::tryPt $w {GetEndPoint}]
        if {$a eq "" || $b eq ""} { ::mcpcap::warn "wire end points unavailable"; continue }
        set aliases {}
        if {![catch {set als [::mcpcap::iter $w NewAliasesIter NextAlias]}]} {
            foreach al $als {
                set xy [::mcpcap::tryPt $al {GetLocation}]
                if {$xy eq ""} { set xy $a }
                lappend aliases [::mcpjson::obj [list name [::mcpjson::str [::mcpcap::tryStr $al {GetName}]] \
                    x [::mcpjson::num [lindex $xy 0]] y [::mcpjson::num [lindex $xy 1]]]]
            }
        }
        set net ""
        set n [::mcpcap::tryCall $w {GetNet}]
        if {$n ne ""} { set net [::mcpcap::tryStr $n {GetNetName GetName}] }
        lappend wires [::mcpjson::obj [list id [::mcpjson::num [incr k]] \
            x1 [::mcpjson::num [lindex $a 0]] y1 [::mcpjson::num [lindex $a 1]] \
            x2 [::mcpjson::num [lindex $b 0]] y2 [::mcpjson::num [lindex $b 1]] \
            net [::mcpjson::str $net] aliases [::mcpjson::arr $aliases]]]
    }
    set symbols [concat \
        [::mcpcap::symbolsOf $page global NewGlobalsIter NextGlobal] \
        [::mcpcap::symbolsOf $page port NewPortsIter NextPort] \
        [::mcpcap::symbolsOf $page offpage NewOffPageConnectorsIter NextOffPageConnector]]
    set w 0; set h 0
    set sz [::mcpcap::tryCall $page {GetPageSize}]
    if {$sz ne ""} {
        catch {set w [DboTclHelper_sGetCSizeCX $sz]; set h [DboTclHelper_sGetCSizeCY $sz]}
    }
    return [::mcpjson::obj [list \
        page [::mcpjson::obj [list schematic [::mcpjson::str $schName] name [::mcpjson::str $pageName] \
              width [::mcpjson::num $w] height [::mcpjson::num $h]]] \
        parts [::mcpjson::arr $parts] wires [::mcpjson::arr $wires] symbols [::mcpjson::arr $symbols] \
        warnings [::mcpjson::strarr $warnings]]]
}

# ---- editing --------------------------------------------------------------------

proc ::mcpcap::setRotation {key degrees} {
    foreach {s p inst page} [::mcpcap::locate $key] break
    set n [expr {(int($degrees) / 90) % 4}]
    if {[catch {$inst SetRotation $n} err]} { error "SetRotation failed: $err" }
    ::mcpcap::evalPage $page
    return [::mcpcap::instGeom $inst]
}

proc ::mcpcap::setMirror {key on} {
    foreach {s p inst page} [::mcpcap::locate $key] break
    set ok 0
    foreach m {SetMirror SetMirrored} {
        if {![catch {$inst $m $on}]} { set ok 1; break }
    }
    if {!$ok} { error "this Capture build exposes no SetMirror on part instances" }
    ::mcpcap::evalPage $page
    return [::mcpcap::instGeom $inst]
}

proc ::mcpcap::moveInst {key x y} {
    foreach {s p inst page} [::mcpcap::locate $key] break
    if {[catch {$inst SetLocation [DboTclHelper_sMakeCPoint $x $y]} err]} { error "SetLocation failed: $err" }
    ::mcpcap::evalPage $page
    return [::mcpcap::instGeom $inst]
}

proc ::mcpcap::setPropOn {inst name value} {
    set st [$inst SetEffectivePropStringValue [::mcpcap::cstr $name] [::mcpcap::cstr $value]]
    if {[catch {$st Failed} failed] == 0 && $failed == 1} { error "Capture refused to set '$name'" }
    if {[string equal -nocase $name "Part Reference"]} {
        catch {$inst SetReference [::mcpcap::cstr $value]}
        catch {$inst SetReferenceDesignator [::mcpcap::cstr $value]}
    }
}

proc ::mcpcap::setProps {key pairs} {
    foreach {s p inst page} [::mcpcap::locate $key] break
    foreach {n v} $pairs { ::mcpcap::setPropOn $inst $n $v }
    ::mcpcap::evalPage $page
    catch {[::mcpcap::activeDesign] MarkModified}
    return [::mcpcap::instGeom $inst]
}

proc ::mcpcap::deleteInst {key} {
    foreach {s p inst page} [::mcpcap::locate $key] break
    set ref [::mcpcap::refOf $inst]
    foreach cmd [list [list $page DeletePartInst $inst] [list $page DeleteObject $inst] [list $inst Delete]] {
        if {![catch {eval $cmd}]} {
            ::mcpcap::evalPage $page
            return [::mcpjson::obj [list deleted [::mcpjson::str $ref] method [::mcpjson::str [lindex $cmd 1]]]]
        }
    }
    error "no delete method worked for $ref (DeletePartInst / DeleteObject / Delete)"
}

# changes: flat list {ref name value ref name value ...}. All-or-nothing.
proc ::mcpcap::bulkSetProps {changes dryRun} {
    set plan {}
    foreach {ref name value} $changes {
        foreach {s p inst page} [::mcpcap::locate $ref] break
        lappend plan [list $inst $page $ref $name [::mcpcap::prop $inst $name] $value]
    }
    set out {}
    foreach item $plan {
        foreach {inst page ref name old new} $item break
        lappend out [::mcpjson::obj [list ref [::mcpjson::str $ref] property [::mcpjson::str $name] \
            old [::mcpjson::str $old] new [::mcpjson::str $new]]]
    }
    if {$dryRun} { return [::mcpjson::obj [list dry_run true changes [::mcpjson::arr $out]]] }
    set done {}
    foreach item $plan {
        foreach {inst page ref name old new} $item break
        if {[catch {::mcpcap::setPropOn $inst $name $new} err]} {
            foreach d [::mcpcap::lrev $done] {
                foreach {i2 pg2 r2 n2 o2 nw2} $d break
                catch {::mcpcap::setPropOn $i2 $n2 $o2}
            }
            error "setting $name on $ref failed ($err); [llength $done] earlier change(s) were rolled back"
        }
        lappend done $item
        ::mcpcap::evalPage $page
    }
    catch {[::mcpcap::activeDesign] MarkModified}
    return [::mcpjson::obj [list dry_run false applied [::mcpjson::num [llength $done]] changes [::mcpjson::arr $out]]]
}

proc ::mcpcap::lrev {l} {
    set out {}
    foreach x $l { set out [linsert $out 0 $x] }
    return $out
}

proc ::mcpcap::refs {} {
    set out {}
    foreach {s p inst} [::mcpcap::allInsts [::mcpcap::activeDesign]] { lappend out [::mcpcap::refOf $inst] }
    return [::mcpjson::strarr $out]
}

proc ::mcpcap::pdfInfo {} {
    set pkgs {}
    foreach n [package names] { if {[string match -nocase *pdf* $n]} { lappend pkgs $n } }
    foreach n {capPdfUtil OrHandlerPDFExport} { catch {package require $n} }
    set procs {}
    foreach ns [namespace children ::] {
        if {[string match -nocase *pdf* $ns]} {
            foreach pr [info procs ${ns}::*] { lappend procs "$pr {[info args $pr]}" }
        }
    }
    foreach pr [info procs *Pdf*] { lappend procs "$pr {[info args $pr]}" }
    return [::mcpjson::obj [list packages [::mcpjson::strarr $pkgs] procs [::mcpjson::strarr $procs]]]
}
