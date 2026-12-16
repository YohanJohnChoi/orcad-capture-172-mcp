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
