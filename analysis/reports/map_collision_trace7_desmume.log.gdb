The target architecture is set to "arm".
[remote] start_remote_1: enter
  [remote] Sending packet: $qSupported:multiprocess+;swbreak+;hwbreak+;qRelocInsn+;fork-events+;vfork-events+;exec-events+;vContSupported+;QThreadEvents+;QThreadOptions+;no-resumed+;memory-tagging+;single-inf-arg+;xmlRegisters=i386;error-message+;multi-wp-addr+#3a
  [remote] Received Ack
  [remote] Packet received: PacketSize=800;swbreak+;hwbreak+;xmlRegisters=arm
  [remote] packet_ok: Packet qSupported (supported-packets) is supported
  [remote] Sending packet: $vCont?#49
  [remote] Received Ack
  [remote] Packet received: 
  [remote] packet_ok: Packet vCont (verbose-resume) is NOT supported
  [remote] Sending packet: $vMustReplyEmpty#3a
  [remote] Received Ack
  [remote] Packet received: 
  [remote] Sending packet: $qExecAndArgs#96
  [remote] Received Ack
  [remote] Packet received: 
  [remote] packet_ok: Packet qExecAndArgs (fetch-exec-and-args) is NOT supported
  [remote] Sending packet: $Hg0#df
  [remote] Received Ack
  [remote] Packet received: 
  [remote] Sending packet: $qTStatus#49
  [remote] Received Ack
  [remote] Packet received: 
  [remote] packet_ok: Packet qTStatus (trace-status) is NOT supported
  [remote] Sending packet: $?#3f
  [remote] Received Ack
  [remote] Packet received: S02
  [remote] Sending packet: $qfThreadInfo#bb
  [remote] Received Ack
  [remote] Packet received: 
  [remote] Sending packet: $qL1200000000000000000#50
  [remote] Received Ack
  [remote] Packet received: 
  [remote] Sending packet: $Hg0#df
  [remote] Received Ack
  [remote] Packet received: 
  [remote] Sending packet: $qC#b4
  [remote] Received Ack
  [remote] Packet received: 
  [remote] Sending packet: $qAttached#8f
  [remote] Received Ack
  [remote] Packet received: 
  [remote] packet_ok: Packet qAttached (query-attached) is NOT supported
warning: No executable has been specified and target does not support
determining executable automatically.  Try using the "file" command.
  [remote] Sending packet: $Hg0#df
  [remote] Received Ack
  [remote] Packet received: 
  [remote] select_thread_for_ambiguous_stop_reply: enter
    [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
    [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
    [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
  [remote] select_thread_for_ambiguous_stop_reply: exit
  [remote] Sending packet: $g#67
  [remote] Received Ack
  [remote] Packet received: 00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000c03e80000000000000080002000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000000
  [remote] Sending packet: $qL1200000000000000000#50
  [remote] Received Ack
  [remote] Packet received: 
  [remote] Sending packet: $m2000800,4#27
  [remote] Received Ack
  [remote] Packet received: 01c3a0e3
  [remote] Sending packet: $m20007fc,4#8f
  [remote] Received Ack
  [remote] Packet received: 4a750000
  [remote] Sending packet: $m2000800,4#27
  [remote] Received Ack
  [remote] Packet received: 01c3a0e3
  [remote] Sending packet: $m20007fc,4#8f
  [remote] Received Ack
  [remote] Packet received: 4a750000
  [remote] Sending packet: $m2000800,2#25
  [remote] Received Ack
  [remote] Packet received: 01c3
  [remote] Sending packet: $m20007fe,2#8f
  [remote] Received Ack
  [remote] Packet received: 0000
  [remote] Sending packet: $m20007fc,2#8d
  [remote] Received Ack
  [remote] Packet received: 4a75
  [remote] Sending packet: $m2000800,2#25
  [remote] Received Ack
  [remote] Packet received: 01c3
  [remote] Sending packet: $m20007fe,2#8f
  [remote] Received Ack
  [remote] Packet received: 0000
  [remote] Sending packet: $m20007fc,2#8d
  [remote] Received Ack
  [remote] Packet received: 4a75
  [remote] Sending packet: $m2000800,4#27
  [remote] Received Ack
  [remote] Packet received: 01c3a0e3
  [remote] Sending packet: $m20007fc,4#8f
  [remote] Received Ack
  [remote] Packet received: 4a750000
  [remote] Sending packet: $m2000800,4#27
  [remote] Received Ack
  [remote] Packet received: 01c3a0e3
  [remote] Sending packet: $m20007fc,4#8f
  [remote] Received Ack
  [remote] Packet received: 4a750000
  [remote] Sending packet: $m2000800,4#27
  [remote] Received Ack
  [remote] Packet received: 01c3a0e3
  [remote] Sending packet: $m2000800,4#27
  [remote] Received Ack
  [remote] Packet received: 01c3a0e3
  [remote] Sending packet: $m2000800,4#27
  [remote] Received Ack
  [remote] Packet received: 01c3a0e3
0x02000800 in ?? ()
[remote] start_remote_1: exit
[remote] Sending packet: $m2020f88,4#67
[remote] Received Ack
[remote] Packet received: f0402de9
Breakpoint 1 at 0x2020f88
[remote] Sending packet: $Z0,2020f88,4#b0
[remote] Received Ack
[remote] Packet received: OK
[remote] packet_ok: Packet Z0 (software-breakpoint) is supported
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 400b1402400b1402f1ffffff18000000400b140201000000400b140200000000000000000000000000000000000000004a000000103b7e0268490202880f0202000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000080
[remote] Sending packet: $qL1200000000000000000#50
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $z0,2020f88,4#d0
[remote] Received Ack
[remote] Packet received: OK

Breakpoint 1, [remote] Sending packet: $m2020f88,4#67
[remote] Received Ack
[remote] Packet received: f0402de9
[remote] Sending packet: $m2020f84,4#63
[remote] Received Ack
[remote] Packet received: d0e60000
[remote] Sending packet: $m2020f88,4#67
[remote] Received Ack
[remote] Packet received: f0402de9
[remote] Sending packet: $m2020f84,4#63
[remote] Received Ack
[remote] Packet received: d0e60000
[remote] Sending packet: $m2020f88,2#65
[remote] Received Ack
[remote] Packet received: f040
[remote] Sending packet: $m2020f86,2#63
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m2020f84,2#61
[remote] Received Ack
[remote] Packet received: d0e6
[remote] Sending packet: $m2020f88,2#65
[remote] Received Ack
[remote] Packet received: f040
[remote] Sending packet: $m2020f86,2#63
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m2020f84,2#61
[remote] Received Ack
[remote] Packet received: d0e6
[remote] Sending packet: $m2020f88,4#67
[remote] Received Ack
[remote] Packet received: f0402de9
[remote] Sending packet: $m2020f84,4#63
[remote] Received Ack
[remote] Packet received: d0e60000
[remote] Sending packet: $m2020f88,4#67
[remote] Received Ack
[remote] Packet received: f0402de9
[remote] Sending packet: $m2020f84,4#63
[remote] Received Ack
[remote] Packet received: d0e60000
[remote] Sending packet: $m2020f88,4#67
[remote] Received Ack
[remote] Packet received: f0402de9
[remote] Sending packet: $m2020f88,4#67
[remote] Received Ack
[remote] Packet received: f0402de9
[remote] Sending packet: $m2020f88,4#67
[remote] Received Ack
[remote] Packet received: f0402de9
0x02020f88 in ?? ()
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m2140b68,4#64
[remote] Received Ack
[remote] Packet received: 08431902
[remote] Sending packet: $m2194308,14#69
[remote] Received Ack
[remote] Packet received: 00406a000000000000c727000000000000000000
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
Breakpoint 2 at 0x208217c
[remote] Sending packet: $Z0,208217c,4#ad
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a0000406a004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e02002808027c210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $qL1200000000000000000#50
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $z0,208217c,4#cd
[remote] Received Ack
[remote] Packet received: OK

Breakpoint 2, [remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
0x0208217c in ?? ()
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m27e3748,100#ce
[remote] Received Ack
[remote] Packet received: a4d205020000000000000000b41b0302000000008000000020682c028000000020682c020100000090f32b02d4cb0502c9f8fffffdf1ffffd102000000000000bc040000a3000000440f00000000000086f2ffffb7070000db030000d801000074a0050205000000000000001c397e0280001f005cad050230312900ffffff7f34000000884b1a020000000018ca050200000000784b1a0228387e02bcec1002f8397e02b4c205020002000000020000000200002b00000028387e0200a40502000000004c31150228387e0274a50502020000004c3115024c311502bca60502a14a1a024c3115023d0000000000000000000000000000000000000000000000
[remote] Sending packet: $m2194308,14#69
[remote] Received Ack
[remote] Packet received: 00406a000000000000c727000000000000000000
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082180,4#32
[remote] Received Ack
[remote] Packet received: 200095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $Z0,2082180,4#7b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a0000c727004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e020028080280210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $z0,2082180,4#9b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Z0,208217c,4#ad
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a0000406a004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e02002808027c210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $qL1200000000000000000#50
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $z0,208217c,4#cd
[remote] Received Ack
[remote] Packet received: OK

Breakpoint 2, [remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
0x0208217c in ?? ()
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m27e3748,100#ce
[remote] Received Ack
[remote] Packet received: a4d205020200000000000000b41b0302000000008000000020682c028000000020682c020100000090f32b02d4cb050204fcfffff9f6ffff970c000000000000980500004a0b0000dc090000000000008df1ffffdd06000059000000d801000074a0050205000000000000001c397e0280001f005cad050230312900ffffff7f34000000884b1a020000000018ca050200000000784b1a0228387e02bcec1002f8397e02b4c205020002000000020000000200002b00000028387e0200a40502000000004c31150228387e0274a50502020000004c3115024c311502bca60502a14a1a024c3115023d0000000000000000000000000000000000000000000000
[remote] Sending packet: $m2194308,14#69
[remote] Received Ack
[remote] Packet received: 00406a0000000000001728000000000000000000
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082180,4#32
[remote] Received Ack
[remote] Packet received: 200095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $Z0,2082180,4#7b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a00001728004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e020028080280210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $z0,2082180,4#9b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Z0,208217c,4#ad
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a0000406a004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e02002808027c210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $qL1200000000000000000#50
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $z0,208217c,4#cd
[remote] Received Ack
[remote] Packet received: OK

Breakpoint 2, [remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
0x0208217c in ?? ()
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m27e3748,100#ce
[remote] Received Ack
[remote] Packet received: a4d205020200000000000000b41b0302000000008000000020682c028000000020682c020100000090f32b02d4cb05029cfbffff02f6ffffb10b000000000000570500006b0a0000e60a00000000000094f1ffffe60600007a000000d801000074a0050205000000000000001c397e0280001f005cad050230312900ffffff7f34000000884b1a020000000018ca050200000000784b1a0228387e02bcec1002f8397e02b4c205020002000000020000000200002b00000028387e0200a40502000000004c31150228387e0274a50502020000004c3115024c311502bca60502a14a1a024c3115023d0000000000000000000000000000000000000000000000
[remote] Sending packet: $m2194308,14#69
[remote] Received Ack
[remote] Packet received: 00406a0000000000006728000000000000000000
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082180,4#32
[remote] Received Ack
[remote] Packet received: 200095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $Z0,2082180,4#7b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a00006728004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e020028080280210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $z0,2082180,4#9b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Z0,208217c,4#ad
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a0000406a004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e02002808027c210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $qL1200000000000000000#50
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $z0,208217c,4#cd
[remote] Received Ack
[remote] Packet received: OK

Breakpoint 2, [remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
0x0208217c in ?? ()
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m27e3748,100#ce
[remote] Received Ack
[remote] Packet received: a4d205020200000000000000b41b0302000000008000000020682c028000000020682c020100000090f32b02d4cb05029cfbffff02f6ffffb10b000000000000570500006b0a0000e60a00000000000094f1ffffe60600007a000000d801000074a0050205000000000000001c397e0280001f005cad050230312900ffffff7f34000000884b1a020000000018ca050200000000784b1a0228387e02bcec1002f8397e02b4c205020002000000020000000200002b00000028387e0200a40502000000004c31150228387e0274a50502020000004c3115024c311502bca60502a14a1a024c3115023d0000000000000000000000000000000000000000000000
[remote] Sending packet: $m2194308,14#69
[remote] Received Ack
[remote] Packet received: 00406a000000000000b728000000000000000000
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082180,4#32
[remote] Received Ack
[remote] Packet received: 200095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $Z0,2082180,4#7b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a0000b728004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e020028080280210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $z0,2082180,4#9b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Z0,208217c,4#ad
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a0000406a004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e02002808027c210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $qL1200000000000000000#50
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $z0,208217c,4#cd
[remote] Received Ack
[remote] Packet received: OK

Breakpoint 2, [remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
0x0208217c in ?? ()
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m27e3748,100#ce
[remote] Received Ack
[remote] Packet received: a4d205020200000000000000b41b0302000000008000000020682c028000000020682c020100000090f32b02d4cb0502eefaffff33f5ffffa70a0000000000004b05000047090000e80b000000000000c7f1ffff4d070000a3000000d801000074a0050205000000000000001c397e0280001f005cad050230312900ffffff7f34000000884b1a020000000018ca050200000000784b1a0228387e02bcec1002f8397e02b4c205020002000000020000000200002b00000028387e0200a40502000000004c31150228387e0274a50502020000004c3115024c311502bca60502a14a1a024c3115023d0000000000000000000000000000000000000000000000
[remote] Sending packet: $m2194308,14#69
[remote] Received Ack
[remote] Packet received: 00406a0000000000000729000000000000000000
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082180,4#32
[remote] Received Ack
[remote] Packet received: 200095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $Z0,2082180,4#7b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a00000729004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e020028080280210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $z0,2082180,4#9b
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Z0,208217c,4#ad
[remote] Received Ack
[remote] Packet received: OK
[remote] Sending packet: $Hc0#db
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $c#63
[remote] Received Ack
[remote] Packet received: S05
[remote] select_thread_for_ambiguous_stop_reply: enter
  [remote] select_thread_for_ambiguous_stop_reply: process_wide_stop = 0
  [remote] select_thread_for_ambiguous_stop_reply: first resumed thread is Thread <main>
  [remote] select_thread_for_ambiguous_stop_reply: is this guess ambiguous? = 0
[remote] select_thread_for_ambiguous_stop_reply: exit
[remote] Sending packet: $g#67
[remote] Received Ack
[remote] Packet received: 00406a0000406a004400000012000000010000000843190224241902553100008ee8100208431902400b140200000000400b140248377e02002808027c210802000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001f000060
[remote] Sending packet: $qL1200000000000000000#50
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $z0,208217c,4#cd
[remote] Received Ack
[remote] Packet received: OK

Breakpoint 2, [remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,2#62
[remote] Received Ack
[remote] Packet received: 0810
[remote] Sending packet: $m208217a,2#60
[remote] Received Ack
[remote] Packet received: 85e5
[remote] Sending packet: $m2082178,2#37
[remote] Received Ack
[remote] Packet received: 0000
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m2082178,4#39
[remote] Received Ack
[remote] Packet received: 000085e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
[remote] Sending packet: $m208217c,4#64
[remote] Received Ack
[remote] Packet received: 081095e5
0x0208217c in ?? ()
[remote] Sending packet: $Hg0#df
[remote] Received Ack
[remote] Packet received: 
[remote] Sending packet: $m27e3748,100#ce
[remote] Received Ack
[remote] Packet received: a4d205020200000000000000b41b0302000000008000000020682c028000000020682c020100000090f32b02d4cb0502eefaffff33f5ffffa70a0000000000004b05000047090000e80b000000000000c7f1ffff4d070000a3000000d801000074a0050205000000000000001c397e0280001f005cad050230312900ffffff7f34000000884b1a020000000018ca050200000000784b1a0228387e02bcec1002f8397e02b4c205020002000000020000000200002b00000028387e0200a40502000000004c31150228387e0274a50502020000004c3115024c311502bca60502a14a1a024c3115023d0000000000000000000000000000000000000000000000
[remote] Sending packet: $m2194308,14#69
[remote] Received Ack
[remote] Packet received: 00406a0000000000005729000000000000000000
[remote] Sending packet: $vKill;a410#33
[remote] Received Ack
[remote] Packet received: 
[remote] packet_ok: Packet vKill (kill) is NOT supported
[remote] Sending packet: $k#6b
[remote] Received Ack
