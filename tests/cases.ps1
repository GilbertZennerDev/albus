# albus test cases. Keys per case:
#   Name    unique name          File   program in the repo (e.g. examples\x.alb)   Src  inline program
#   Stdin   string or lines      Seed   ALBUS_SEED                                  NoFile  call without a file
#   Expect  exact stdout (trailing newlines ignored)
#   Files   @{ 'name' = 'content' } files the program must have written
#   Match   list of regexes the stdout must match (for long output such as a whole page)
#   Error   regex on stderr; the exit code must then be non-zero
#   NoTrace stderr must not show a Python traceback
#   Setup   @{ 'sub/x.alb' = 'content' } helper files written next to case.alb before the run
#   Todo    known gap: reason; case may fail until the gap is closed (then remove Todo)
# Running: pwsh tests\run-tests.ps1   (-Filter "if_*", -Show prints the real output)

@(
    # ---------------- the example programs ----------------
    @{ Name = 'example_hello'; File = 'examples/hello.alb'; Expect = 'bla' }
    @{ Name = 'example_load'; File = 'examples/load.alb'; Expect = @'
Level 1: Der Anfang
Level 1: Der Anfang
'@ }
    @{ Name = 'example_thing_basics'; File = 'examples/thing_basics.alb'; Expect = @'
all items, one per line
apple
pear
first item (item 0)
apple
size
2
field kind
fruit
everything as json
{"kind": "fruit", "items": ["apple", "pear"]}
'@ }
    @{ Name = 'example_thing_single'; File = 'examples/thing_single.alb'; Expect = @'
5
7
3
reference
'@ }
    @{ Name = 'example_thing_copy'; File = 'examples/thing_copy.alb'; Expect = @'
hero: {"name": "Anna", "hp": 10, "level": 3}
boss: {"name": "Boss", "hp": 200, "level": 3}
twin: {"name": "Anna", "hp": 10, "level": 3}
'@ }
    @{ Name = 'example_hello_name'; File = 'examples/hello_name.alb'; Stdin = 'Anna'; Expect = 'hello Anna !' }
    @{ Name = 'example_hello_name_eof'; File = 'examples/hello_name.alb'; Stdin = $null; Expect = '' }
    @{ Name = 'example_texteditor'; File = 'examples/texteditor.alb'; Stdin = 'hallo', 'welt', 'exit'; Expect = @'
hallo
hallo
welt
'@ }
    @{ Name = 'example_texteditor_ends_on_eof'; File = 'examples/texteditor.alb'; Stdin = 'a'; Expect = 'a' }
    @{ Name = 'example_texteditor_exit_first'; File = 'examples/texteditor.alb'; Stdin = 'exit', 'never'; Expect = '' }
    @{ Name = 'example_counter'; File = 'examples/counter.alb'; Stdin = '', '', ''; Expect = "1`n2`n3" }
    @{ Name = 'example_counter_ignores_other_keys'; File = 'examples/counter.alb'; Stdin = 'x', 'space', 'down', ''; Expect = "1`n2`n3" }
    @{ Name = 'example_counter_eof_stops'; File = 'examples/counter.alb'; Stdin = ''; Expect = '1' }
    @{ Name = 'example_yes_no_yes'; File = 'examples/yes_no.alb'; Stdin = 'yes'; Expect = "Yes/No`nYou said yes" }
    @{ Name = 'example_yes_no_no_any_case'; File = 'examples/yes_no.alb'; Stdin = 'NO'; Expect = "Yes/No`nYou said no" }
    @{ Name = 'example_yes_no_padded'; File = 'examples/yes_no.alb'; Stdin = '  Yes  '; Expect = "Yes/No`nYou said yes" }
    @{ Name = 'example_yes_no_chaos'; File = 'examples/yes_no.alb'; Stdin = 'maybe'; Expect = "Yes/No`nI did not understand" }
    @{ Name = 'example_yes_no_empty_is_chaos'; File = 'examples/yes_no.alb'; Stdin = ''; Expect = "Yes/No`nI did not understand" }
    @{ Name = 'example_notiz_writes_md'; File = 'examples/notiz.alb'; Stdin = 'my note'; Expect = ''; Files = @{ 'notiz.md' = 'my note' } }
    @{ Name = 'example_guess_wins'; File = 'examples/guess.alb'; Seed = 7; Stdin = '5', '12', '10'; Expect = @'
Ich denke an eine Zahl von 1 bis 10
zu klein
zu gross
richtig nach 3 Versuchen
'@ }
    @{ Name = 'example_guess_wrong_input_is_zero'; File = 'examples/guess.alb'; Seed = 7; Stdin = 'abc', '10'; Expect = @'
Ich denke an eine Zahl von 1 bis 10
zu klein
richtig nach 2 Versuchen
'@ }
    @{ Name = 'example_shopping'; File = 'examples/shopping.alb'; Stdin = 'milk', 'eggs', 'exit'; Expect = @'
milk
milk
eggs
'@ }

    # ---------------- write ----------------
    @{ Name = 'write_basics'; Src = @'
write "hello" to console
write "a" and "b" and 3 to console
write 2.5 to console
write "no to needed"
write "going to town" to console
'@; Expect = @'
hello
a b 3
2.5
no to needed
going to town
'@ }
    @{ Name = 'write_empty_string'; Src = 'write "" to console'; Expect = '' }

    # ---------------- comments, whitespace ----------------
    @{ Name = 'comments_hash_and_slashes'; Src = @'
#label line
write "a#b" to console   # trailing comment
write "c//d" to console  // trailing comment
// whole line
write "end" to console
'@; Expect = @'
a#b
c//d
end
'@ }
    @{ Name = 'blank_lines_ignored'; Src = "write `"a`" to console`n`n`n   `nwrite `"b`" to console"; Expect = "a`nb" }
    @{ Name = 'tabs_as_indent'; Src = "fn f with x:`n`twrite x to console`n`twrite `"twice`" to console`nf `"tab ok`""; Expect = "tab ok`ntwice" }
    @{ Name = 'tabs_and_spaces_mixed'; Src = "fn f:`n    write `"spaces`" to console`n`twrite `"tab`" to console`nf"; Expect = "spaces`ntab" }

    # ---------------- variables, save ----------------
    @{ Name = 'save_from_and_to'; Src = @'
save "one" as a
save a as b
write a and b to console
save a to c
write c to console
'@; Expect = "one one`none" }
    @{ Name = 'save_number'; Src = "save 42 as n`nwrite n to console"; Expect = '42' }
    @{ Name = 'save_overwrites'; Src = "save `"x`" as a`nsave `"y`" as a`nwrite a to console"; Expect = 'y' }
    @{ Name = 'unknown_name_is_error'; Src = 'write nope to console'; Error = "'nope' kenne ich nicht" }
    @{ Name = 'unknown_name_clean_message'; Src = 'write nope to console'; Error = "kenne ich nicht"; NoTrace = $true }

    # ---------------- functions ----------------
    @{ Name = 'fn_call_styles'; Src = @'
fn greet with who:
    write "hi" and who to console
fn twice with a and b:
    write a to console
    write b to console
fn pair with a, b:
    a
greet "Anna"
exec greet "Bob"
exec twice "x", "y"
exec twice "p" and "q"
write pair "first", "second" to console
'@; Expect = "hi Anna`nhi Bob`nx`ny`np`nq`nfirst" }
    @{ Name = 'fn_nested_call_without_brackets'; Src = @'
fn shout with text:
    text
fn say with text:
    write text to console
say shout "deep"
'@; Expect = 'deep' }
    @{ Name = 'fn_result_value_and_none'; Src = @'
fn five:
    5
fn nothing:
    write "side" to console
write five to console
save nothing as r
write "after" to console
'@; Expect = "5`nside`nafter" }
    @{ Name = 'ref_param_changes_original'; Src = @'
fn swap with ref a, ref b:
    save a as tmp
    save b as a
    save tmp as b
fn bump with ref n:
    up n 10
fn outer with ref m:
    bump m
fn twice with v:
    save v times 2 as v
    v
save 1 as x
save 2 as y
swap x y
write x and y to console
bump x
outer y
write x and y to console
save 4 as z
write twice z to console
write z to console
'@; Expect = "2 1`n12 11`n8`n4" }
    @{ Name = 'ref_param_needs_variable'; Src = "fn bump with ref n:`n    up n`nbump 5"; Error = 'Zeile 3.*ref'; NoTrace = $true }
    @{ Name = 'return_ternary_with_cancel'; Src = @'
fn f with n:
    return if n lt 0 cancel -1 lest chaos n
    write "nie" to console
write f -5 to console
write f 7 to console
fn g with n:
    return if n equal 1 10 lest chaos 20
write g 1 to console
write g 2 to console
'@; Expect = "-1`n7`n10`n20" }
    @{ Name = 'ternary_gives_value'; Src = @'
fn sign with n:
    if n lt 0 "minus" lest n equal 0 "zero" lest chaos "plus"
write sign -3 to console
write sign 0 to console
write sign 7 to console
save if 1 lt 2 "yes" lest chaos "no" as word
write word to console
save if 2 lt 1 "yes" lest chaos "no" as other
write other to console
'@; Expect = "minus`nzero`nplus`nyes`nno" }
    @{ Name = 'step_up_down_mult_div'; Src = @'
save 10 as n
up n 5
write n to console
down n 3
write n to console
mult n 5
write n to console
div n 4
write n to console
up n
down n
div n 0
write n to console
'@; Expect = "15`n12`n60`n15`n15000.0" }
    @{ Name = 'step_mult_needs_number'; Src = "save 2 as n`nmult n"; Error = 'Zeile 2.*mult'; NoTrace = $true }
    @{ Name = 'fn_typed_result'; Src = @'
fn name:
    text from "albus"
write name to console
'@; Expect = 'albus' }
    @{ Name = 'fn_params_are_local'; Src = @'
fn f with x:
    save x as y
f "inner"
write y to console
'@; Error = "'y' kenne ich nicht" }
    @{ Name = 'fn_implicit_param_via_exec'; Src = @'
save "from global" as text
fn say with text:
    write text to console
exec say
'@; Expect = 'from global' }
    @{ Name = 'fn_implicit_param_bare_call'; Src = @'
save "from global" as text
fn say with text:
    write text to console
say
'@; Expect = 'from global' }
    @{ Name = 'fn_defined_after_use'; Src = @'
hello
fn hello:
    write "late" to console
'@; Expect = 'late' }
    @{ Name = 'fn_unknown_call_is_error'; Src = 'exec missing_fn'; Error = 'missing_fn' }

    # ---------------- prog ----------------
    @{ Name = 'prog_plain_block'; Src = @'
prog demo:
    fn go:
        write "in prog" to console
    exec go
'@; Expect = 'in prog' }
    @{ Name = 'prog_with_params_runs_on_exec'; Src = @'
prog hello with who:
    write "hi" and who to console
write "start" to console
exec hello "world"
exec hello "again"
'@; Expect = "start`nhi world`nhi again" }

    # ---------------- exec, exit ----------------
    @{ Name = 'exit_stops_program'; Src = "write `"before`" to console`nexit`nwrite `"after`" to console"; Expect = 'before' }
    @{ Name = 'exit_inside_function'; Src = "fn quit:`n    write `"bye`" to console`n    exit`nquit`nwrite `"never`" to console"; Expect = 'bye' }
    @{ Name = 'as_such_trigger_exit'; Src = @'
init text exit as such as exit()
init text t
add "a" to t lest be exit
write bigtext t to console
add "exit" to t lest be exit
write "not reached" to console
'@; Expect = 'a' }

    # ---------------- cinput ----------------
    @{ Name = 'cinput_reads_lines'; Src = @'
save cinput as a
save cinput as b
write a and b to console
'@; Stdin = 'one', 'two'; Expect = 'one two' }
    @{ Name = 'cinput_eof_quits_cleanly'; Src = @'
write "ask" to console
save cinput as x
write "got" and x to console
'@; Stdin = $null; Expect = 'ask' }
    @{ Name = 'cinput_with_input'; Src = @'
write "ask" to console
save cinput as x
write "got" and x to console
'@; Stdin = 'v'; Expect = "ask`ngot v" }

    # ---------------- compare, if ----------------
    @{ Name = 'compare_numbers_and_texts'; Src = @'
write compare 1 and 2 to console
write compare 2 and 2 to console
write compare 3 and 2 to console
write compare "a" and "b" to console
'@; Expect = "lt`nequal`nmt`nlt" }
    @{ Name = 'if_chain_lt_equal_mt'; Src = @'
fn judge with n:
    if n lt 5 do write "small" to console lest n equal 5 do write "five" to console lest n mt 5 do write "big" to console
exec judge 1
exec judge 5
exec judge 9
'@; Expect = "small`nfive`nbig" }
    @{ Name = 'if_word_forms'; Src = @'
if 1 less than 2 do write "lt-words" to console
if 2 more than 1 do write "mt-words" to console
if 2 equal to 2 do write "eq-words" to console
if 2 less than 1 do write "wrong" to console
'@; Expect = "lt-words`nmt-words`neq-words" }
    @{ Name = 'if_first_true_branch_only'; Src = 'if 1 lt 2 do write "first" to console lest 1 lt 3 do write "second" to console'; Expect = 'first' }
    @{ Name = 'if_chaos_is_fallback'; Src = 'if 2 lt 1 do write "no" to console lest chaos do write "fallback" to console'; Expect = 'fallback' }
    @{ Name = 'if_no_match_no_chaos_does_nothing'; Src = "if 2 lt 1 do write `"no`" to console`nwrite `"end`" to console"; Expect = 'end' }
    @{ Name = 'if_do_with_function_name'; Src = @'
fn yes:
    write "called" to console
if 1 lt 2 do yes
'@; Expect = 'called' }
    @{ Name = 'if_without_do_works'; Src = 'if 1 lt 2 write "x" to console lest chaos write "y" to console'; Expect = 'x' }
    @{ Name = 'if_without_do_later_branch'; Src = "save 5 as n`nif n lt 2 write `"x`" to console lest n equal 4 plus 1 write `"five`" to console"; Expect = 'five' }
    @{ Name = 'if_compares_texts'; Src = 'if "a" lt "b" do write "ok" to console'; Expect = 'ok' }
    @{ Name = 'if_without_action_gives_clear_message'; Src = "write `"a`" to console`nif 1 lt 2 do"; Error = '(?i)(zeile|line) 2' }

    # ---------------- counter, up, add, loop until ----------------
    @{ Name = 'counter_up_add'; Src = @'
init counter n
write n to console
up n
up n
write n to console
add 5 to n
write n to console
'@; Expect = "0`n2`n7" }
    @{ Name = 'loop_until_counts'; Src = @'
fn run with limit:
    init counter i
    loop until i equals limit:
        up i
        write i to console
exec run 0
exec run 3
'@; Expect = "1`n2`n3" }
    @{ Name = 'loop_until_with_cinput'; Src = @'
fn run:
    init text line
    loop until line equals "stop":
        save cinput as line
        write "got" and line to console
exec run
'@; Stdin = 'a', 'stop', 'b'; Expect = "got a`ngot stop" }
    @{ Name = 'loop_endless_ends_on_exit'; Src = @'
init text exit as such as exit()
init text sink
fn step:
    save cinput as line
    write line to console
    add line to sink lest be exit
fn run:
    loop step
exec run
'@; Stdin = 'a', 'exit', 'never'; Expect = "a`nexit" }

    # ---------------- text, add, bigtext, cursor ----------------
    @{ Name = 'add_to_text_appends_lines'; Src = @'
init text t
add "a" to t
add "b" to t
write bigtext t to console
write t to console
'@; Expect = "a`nb`na`nb" }
    @{ Name = 'add_with_lest_be_adds_other_values'; Src = @'
init text stop as such
init text t
add "one" to t lest be stop
add "stop" to t lest be stop
write bigtext t to console
'@; Expect = 'one' }
    @{ Name = 'cursor_follows_add_and_delete'; Src = @'
init cursor cursor at 0,0
init text t
write cursor to console
add "x" to t
add "y" to t
write cursor to console
delete last of t
write cursor to console
'@; Expect = "[0, 0]`n[2, 0]`n[1, 0]" }
    @{ Name = 'cursor_start_position'; Src = "init cursor cursor at 3,4`nwrite cursor to console"; Expect = '[3, 4]' }
    @{ Name = 'first_last_line_delete'; Src = @'
init text t
add "one" to t
add "two" to t
add "three" to t
write first of t to console
write last of t to console
write line 1 of t to console
write line 9 of t to console
write "x" to console
delete last of t
write bigtext t to console
delete last of t
delete last of t
delete last of t
write "end" to console
'@; Expect = "one`nthree`ntwo`n`nx`none`ntwo`nend" }

    # ---------------- random, number ----------------
    @{ Name = 'random_same_bounds'; Src = 'write random 5 and 5 to console'; Expect = '5' }
    @{ Name = 'random_stays_in_bounds'; Seed = 1; Src = @'
fn run:
    init counter i
    loop until i equals 200:
        up i
        save random 1 and 3 as r
        if r lt 1 do write "low" to console lest r mt 3 do write "high" to console
    write "done" to console
exec run
'@; Expect = 'done' }
    @{ Name = 'random_seed_is_repeatable'; Seed = 42; Src = @'
write random 1 and 1000000 to console
write random 1 and 1000000 to console
'@; Expect = "496668`n477947" }
    @{ Name = 'number_conversion'; Src = @'
write number "42" to console
write number " 7 " to console
write number "abc" to console
write number "" to console
'@; Expect = "42`n7`n0`n0" }

    # ---------------- load, save to file ----------------
    @{ Name = 'load_returns_file_content'; Src = @'
save load "examples/level.txt" as x
write x to console
'@; Expect = 'Level 1: Der Anfang' }
    @{ Name = 'load_missing_file_is_error'; Src = 'save load "nofile.txt" as x'; Error = 'nofile\.txt' }
    @{ Name = 'load_missing_file_clean_message'; Src = 'save load "nofile.txt" as x'; Error = 'nofile\.txt'; NoTrace = $true }
    @{ Name = 'save_to_quoted_file'; Src = @'
save "plain" to "out1.txt"
save 5 to "n.txt"
'@; Files = @{ 'out1.txt' = 'plain'; 'n.txt' = '5' } }
    @{ Name = 'save_adds_extension'; Src = @'
save "md" to "notes" as file as md
save "z" to "a.md" as file as md
'@; Files = @{ 'notes.md' = 'md'; 'a.md' = 'z' } }
    @{ Name = 'save_file_name_from_variable'; Src = @'
fn put_it with fname:
    save "data" to fname as file
exec put_it "named.txt"
'@; Files = @{ 'named.txt' = 'data' } }
    @{ Name = 'save_empty_name_is_untitled'; Src = @'
init text name
save "data" to name as file
'@; Files = @{ 'untitled.txt' = 'data' } }
    @{ Name = 'save_multiline_text'; Src = @'
init text t
add "one" to t
add "two" to t
save t to "list.txt"
'@; Files = @{ 'list.txt' = "one`ntwo`n" } }

    # ---------------- use (standard library) ----------------
    @{ Name = 'use_loads_library'; Src = @'
use yesno
write YesNo to console
'@; Expect = 'Yes/No' }
    @{ Name = 'use_twice_loads_once'; Src = @'
use yesno
write YesNo to console
use yesno
write ConfirmYes to console
'@; Expect = "Yes/No`nYou said yes" }
    @{ Name = 'use_unknown_library'; Src = 'use nothing_here'; Error = "Bibliothek 'nothing_here' gibt es nicht" }
    @{ Name = 'use_editor_pulls_in_other_libs'; Src = @'
use editor
write cursor to console
write "ok" and "files" to console
'@; Expect = "[0, 0]`nok files" }
    @{ Name = 'use_project_overrides_library'; Src = @'
use yesno
save "Ja/Nein" as YesNo
write YesNo to console
'@; Expect = 'Ja/Nein' }

    # ---------------- pick: write X lest buffer be Y ----------------
    @{ Name = 'pick_without_chaos_stays_silent'; Src = @'
save "yes!" as ConfirmYes
save "huh" as ConfirmChaos
save "other" as buffer
write ConfirmYes lest buffer be No
write "end" to console
'@; Expect = 'end' }

    # ---------------- parser: errors come before the program starts ----------------
    @{ Name = 'parse_error_stops_before_any_output'; Src = "write `"a`" to console`nif 1 lt 2 do"; Expect = ''; Error = 'Zeile 2'; NoTrace = $true }
    @{ Name = 'parse_error_names_the_line'; Src = "write `"a`" to console`n`nsave x"; Error = 'Zeile 3.*save'; NoTrace = $true }
    @{ Name = 'parse_error_after_do_missing_action'; Src = 'if 1 lt 2 do'; Error = 'Zeile 1.*Aktion'; NoTrace = $true }
    @{ Name = 'parse_error_add_without_to'; Src = 'add 1'; Error = 'Zeile 1.*add'; NoTrace = $true }
    @{ Name = 'parse_error_loop_until_without_equals'; Src = "fn f:`n    loop until x:`n        up x"; Error = 'Zeile 2.*equals'; NoTrace = $true }
    @{ Name = 'parse_error_in_second_if_branch'; Src = 'if 1 lt 2 write "a" to console lest chaos do'; Error = 'Zeile 1'; NoTrace = $true }
    @{ Name = 'runtime_error_names_the_line'; Src = "write `"a`" to console`nwrite nope to console"; Expect = 'a'; Error = 'Zeile 2.*nope'; NoTrace = $true }
    @{ Name = 'runtime_error_inside_function_names_its_line'; Src = "fn f:`n    write nope to console`nexec f"; Error = 'Zeile 2.*nope'; NoTrace = $true }
    @{ Name = 'error_in_library_names_the_library'; Src = "use nothing_here"; Error = 'Zeile 1.*nothing_here'; NoTrace = $true }

    # ---------------- the command line ----------------
    @{ Name = 'cli_usage_without_file'; NoFile = $true; Error = 'Aufruf: python albus.py datei.alb' }
    @{ Name = 'cli_missing_program_file'; File = 'does_not_exist.alb'; Error = 'does_not_exist' }
    @{ Name = 'cli_missing_program_file_clean_message'; File = 'does_not_exist.alb'; Error = 'does_not_exist'; NoTrace = $true }
    @{ Name = 'cli_empty_program_does_nothing'; Src = ''; Expect = '' }
    @{ Name = 'cli_umlauts_survive'; Src = 'write "Grüße, Welt: äöüß" to console'; Expect = 'Grüße, Welt: äöüß' }
    # ---------------- Alltagswörter, Vorschläge, test/expect [vorläufig] ----------------
    @{ Name = 'lib_upper_lower_trim'; Src = @'
save "  Hallo  " as t
write upper trim t to console
write lower trim t to console
'@; Expect = 'HALLO
hallo' }
    @{ Name = 'lib_replace_contains'; Src = @'
write replace "a-b" "-" "+" to console
write contains "abc" "b" to console
'@; Expect = 'a+b
yes' }
    @{ Name = 'suggest_typo_in_line_start'; Src = @'
save 5 as zahl
writ zahl to console
'@; Error = "Zeile 2.*Meintest du 'write'"; NoTrace = $true }
    @{ Name = 'suggest_typo_in_name'; Src = @'
save 5 as zahl
write zhal to console
'@; Error = 'kenne ich nicht'; NoTrace = $true }
    @{ Name = 'test_blocks_do_not_run_with_program'; Src = @'
fn d with n:
    n times 2
write d 4 to console
test "x":
    expect d 4 equal 9
'@; Expect = '8' }
    @{ Name = 'expect_outside_test_is_error'; Src = @'
expect 1 equal 1
'@; Error = 'Zeile 1.*test-Block'; NoTrace = $true }
    @{ Name = 'test_needs_name_and_colon'; Src = @'
test foo
    expect 1 equal 1
'@; Error = 'Zeile 1.*test'; NoTrace = $true }
    # ---------------- cube3d: Zahlen, bigdata, Ordner-Lader, Raycaster [vorläufig] ----------------
    @{ Name = 'example_cube3d_loads_folders'; File = 'examples/cube3d.alb'; Stdin = 'q'; Env = @{ ALBUS_WINDOW = '0' }; Expect = $null }
    @{ Name = 'cube3d_assets_by_local_name'; Src = @'
use assets
load_models "examples/cube3d/models"
load_textures "examples/cube3d/textures"
load_sounds "examples/cube3d/sounds"
write 3dmodels to console
write 3dmodels.hero.blend to console
write textures.wall.png and size of textures to console
write sounds.step.wav to console
'@; Expect = @'
crate.blend hero.blend
examples/cube3d/models/hero.blend
examples/cube3d/textures/wall.png 2
examples/cube3d/sounds/step.wav
'@ }
    @{ Name = 'cube3d_get_unknown_file_names_choices'; Src = @'
get models as such from "examples/cube3d/models"
write models.ghost.blend to console
'@; Error = 'Zeile 2.*ghost\.blend.*crate\.blend'; NoTrace = $true }
    @{ Name = 'cube3d_get_missing_folder'; Src = 'get x as such from "nowhere"'; Error = 'Zeile 1.*nowhere'; NoTrace = $true }
    @{ Name = 'cube3d_get_wrong_form'; Src = 'get x from "a"'; Error = 'Zeile 1.*get'; NoTrace = $true }
    @{ Name = 'math_prefix_words'; Src = @'
write plus 2 and times 3 and 4 to console
write minus 1 and 5 to console
write over 7 and 2 and over 8 and 2 to console
write round over 22 and 7 and 2 to console
write sqrt 16 and floor 2.9 and sin 90 and cos 0 to console
'@; Expect = @'
14
-4
3.5 4
3.14
4.0 2 1.0 1.0
'@ }
    @{ Name = 'math_divide_by_zero'; Src = 'write over 1 and 0 to console'; Expect = '1000.0' }
    @{ Name = 'bigdata_item_save'; Src = @'
init bigdata d
add 4 to d
add 9 to d
save 7 to item 0 of d
write item 0 of d and item 1 of d and size of d to console
'@; Expect = '7 9 2' }
    @{ Name = 'bigdata_item_out_of_range'; Src = @'
init bigdata d
write item 0 of d to console
'@; Error = 'Zeile 2.*item 0'; NoTrace = $true }
    @{ Name = 'thing_takes_any_value'; Src = @'
init thing d
add "x" to d
add 4 to d
write item 0 of d and item 1 of d to console
'@; Expect = 'x 4' }
    @{ Name = 'digit_name_is_one_word'; Src = @'
save "ok" as 3d
write 3d to console
'@; Expect = 'ok' }
    @{ Name = 'set_plus_changes_target'; Src = @'
save 1 as n
set n plus 4
write n to console
'@; Expect = '5' }
    @{ Name = 'raycast_start_and_walls'; Src = @'
use cube3d
load_level "examples/cube3d/level1.txt"
write player_x and player_y and player_angle to console
move 0.5
write player_x and player_y to console
move 50
write player_x and player_y to console
turn 90
write player_angle to console
'@; Expect = @'
2.5 4.5 270
2.5 4.0
2.5 3.2
0
'@ }
    @{ Name = 'raycast_frame_facing_wall'; Src = @'
use cube3d
save 6 as view_width
save 2 as view_height
save "111`n1N1`n111`n" to "lv.txt"
load_level "lv.txt"
show_view
turn 45
show_view
'@; Expect = @'
%%%%%%
%%%%%%
%%%#@@
%%%#@@
'@ }
    @{ Name = 'raycast_level_needs_start'; Src = @'
save "111`n101`n111`n" to "lv.txt"
load_level "lv.txt"
'@; Error = 'Zeile 2.*Startpunkt'; NoTrace = $true }
    @{ Name = 'raycast_needs_level'; Src = 'show_view'; Error = 'Zeile 1.*load_level'; NoTrace = $true }
    @{ Name = 'raycast_keys_move_and_turn'; Src = @'
use cube3d
load_level "examples/cube3d/level1.txt"
fn where_am_i:
    write player_x and player_y and player_angle to console
on key p do where_am_i
loop keypress
'@; Stdin = 'w', 'p', 'd', 'p', 'a', 'a', 'p', 'x', 'w', 'q', 'p'; Expect = @'
2.5 4.25 270
2.5 4.25 280
2.5 4.25 260
'@ }
    @{ Name = 'raycast_window_mouse_turns'; Src = @'
use cube3d
load_level "examples/cube3d/level1.txt"
fn where_am_i:
    write player_x and player_y and player_angle to console
on key p do where_am_i
exec run_game
'@; Env = @{ ALBUS_WINDOW = '1'; SDL_VIDEODRIVER = 'dummy'; SDL_AUDIODRIVER = 'dummy'; ALBUS_KEYS = 'mouse:100,p,q' }; Expect = @'
2.5 4.5 285.0
'@ }
    # Fenster-Modus ohne Bildschirm: Tasten kommen aus ALBUS_KEYS, Texturen werden wirklich gezeichnet
    @{ Name = 'raycast_window_textured'; Src = @'
use cube3d
load_textures "examples/cube3d/textures"
load_level "examples/cube3d/level1.txt"
fn where_am_i:
    write player_x and player_y and player_angle to console
on key p do where_am_i
exec run_game
'@; Env = @{ ALBUS_WINDOW = '1'; SDL_VIDEODRIVER = 'dummy'; SDL_AUDIODRIVER = 'dummy'; ALBUS_KEYS = 'w,p,d,p,q,p' }; Expect = @'
2.5 4.25 270
2.5 4.25 280
'@ }
    # Raycasting in reinem albus (lib\raycast.alb): dasselbe Bild wie der eingebaute Raycaster (40 Spalten; 2 Blickrichtungen ohne Randleerzeichen)
    @{ Name = 'raycast_pure_albus_same_picture_150'; Src = @'
use raycast
load_level "examples/cube3d/level1.txt"
save 40 as view_columns
turn 150
show_view
'@; Expect = @'
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
#############%%%%%%%%%%%%%%%%%%%%%%%%%%%
'@ }
    @{ Name = 'raycast_pure_albus_same_picture_200'; Src = @'
use raycast
load_level "examples/cube3d/level1.txt"
save 40 as view_columns
turn 200
show_view
'@; Expect = @'
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###
'@ }
    # dasselbe im Fenster ohne Bildschirm: die albus-Spalten werden mit Texturen gezeichnet, Spiel laeuft weiter
    @{ Name = 'raycast_pure_albus_window'; Src = @'
use cube3d
use raycast
load_textures "examples/cube3d/textures"
load_level "examples/cube3d/level1.txt"
fn where_am_i:
    write player_x and player_y and player_angle to console
on key p do where_am_i
exec run_game
'@; Env = @{ ALBUS_WINDOW = '1'; SDL_VIDEODRIVER = 'dummy'; SDL_AUDIODRIVER = 'dummy'; ALBUS_KEYS = 'w,p,d,p,q,p' }; Expect = @'
2.5 4.25 270
2.5 4.25 280
'@ }
    @{ Name = 'example_fahrenheit451_burns'; File = 'examples/fahrenheit451.alb'; Env = @{ ALBUS_WINDOW = '1'; SDL_VIDEODRIVER = 'dummy'; SDL_AUDIODRIVER = 'dummy'; ALBUS_KEYS = 'w,w,d,mouse:80,tick,q' }; Expect = 'It was a pleasure to burn.' }
    # Fahrenheit-451-Level mit Feuer (fire = 1): Fenster, Maus und tick-Taste laufen mit dem albus-Raycaster
    @{ Name = 'fahrenheit451_fire_window'; Src = @'
use cube3d
use raycast
load_textures "examples/fahrenheit451/textures"
load_level "examples/fahrenheit451/level.txt"
save 40 as view_columns
save 1 as fire
fn where_am_i:
    write player_x and player_y and player_angle to console
on key p do where_am_i
exec run_game
'@; Env = @{ ALBUS_WINDOW = '1'; SDL_VIDEODRIVER = 'dummy'; SDL_AUDIODRIVER = 'dummy'; ALBUS_KEYS = 'p,w,p,mouse:80,p,tick,q,p' }; Expect = @'
10.5 8.5 270
10.5 8.25 270
10.5 8.25 282.0
'@ }
    # Webserver (provisional): Anfragen kommen aus ALBUS_WEB_REQUESTS, kein Socket
    @{ Name = 'web_pages_404_escape_redirect'; Src = @'
fn home with name:
    join "hi " and name
fn go:
    redirect "/"
fn not_found:
    "nothing here"
on path "/" do home
on path "/go" do go
serve 0
'@; Env = @{ ALBUS_WEB_REQUESTS = 'GET /;GET /?name=<b>;GET /go;GET /zzz;GET /x/../y' }; Expect = @'
GET / -> 200
hi 
GET /?name=<b> -> 200
hi &lt;b&gt;
GET /go -> 303 /
GET /zzz -> 404
nothing here
GET /x/../y -> 404
nothing here
'@ }
    @{ Name = 'web_error_is_500_server_goes_on'; Src = @'
fn bad:
    load "no_such_file.txt"
fn fine:
    "ok"
on path "/bad" do bad
on path "/fine" do fine
serve 0
'@; Env = @{ ALBUS_WEB_REQUESTS = 'GET /bad;GET /fine' }; NoTrace = $true; Expect = @'
GET /bad -> 500
500 error in page: Zeile 2: Datei 'no_such_file.txt' gibt es nicht
GET /fine -> 200
ok
'@ }
    @{ Name = 'example_hello_web'; File = 'examples/hello_web.alb'; Env = @{ ALBUS_WEB_REQUESTS = 'GET /?name=Ann' }; Expect = @'
GET /?name=Ann -> 200
<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>hello</title><style>body{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:2rem auto;padding:0 1rem;color:#222}input,textarea,button{font:inherit;padding:.4rem;margin:.2rem 0}pre{white-space:pre-wrap}</style></head><body><h1>hello Ann</h1></body></html>
'@ }
    @{ Name = 'example_sights_web'; File = 'examples/sights_web.alb'; Packages = @('ui'); Env = @{ ALBUS_WEB_REQUESTS = 'POST /save?text=Pisa<b>%26x;GET /;GET /nope' }; Match = @(
        'POST /save\?text=Pisa<b>%26x -> 303 /', "<title>sights</title>", "class='brand' href='/'>sights</a>", 'hsl\(196 62% 24%\)',
        "<div class='card'><h3>Colosseum</h3><p class='muted'>Rome</p></div>", "<form method='post' action='/save'>",
        "<li class='card'>Pisa&lt;b&gt;&amp;x</li>", 'GET /nope -> 404') }
    @{ Name = 'pkg_ui_escapes_literals_once'; Packages = @('ui'); Env = @{ ALBUS_WEB_REQUESTS = 'GET /' }; Src = @'
use ui
fn home:
    app "a<b"
    card "x&y" and "<i>z</i>"
    done
on path "/" do home
serve 0
'@; Match = @('<title>a&lt;b</title>', "<h3>x&amp;y</h3><p class='muted'>&lt;i&gt;z&lt;/i&gt;</p>") }
    @{ Name = 'if_elif_default_carry_subject'; Src = @'
prog t:
    fn pick with a:
        if a be 1 write "eins" elif 2 write "zwei" default write "viele"
    pick 1
    pick 2
    pick 9
'@; Match = @('(?s)^eins\r?\nzwei\r?\nviele') }
    @{ Name = 'inline_fn_and_fnless_definition'; Src = @'
prog t:
    fn multi with n: 4*n
    mult with a and x: a*x
    write multi 5
    write mult 2 and 6
'@; Match = @('(?s)^20\r?\n12') }
    @{ Name = 'function_specialization'; Src = @'
prog t:
    mult with a and x: a*x
    mult3 with x: a = 3
    write mult3 5
'@; Match = @('(?s)^15') }
    @{ Name = 'as_such_with_format'; Src = @'
prog t:
    save adam_brown as such as name: "Adam Brown"
    write field name of adam_brown
'@; Match = @('(?s)^Adam Brown') }
    @{ Name = 'repeat_suffix_xN'; Src = @'
prog t:
    write n to console x3 and start with 0
    write "hi" x2
'@; Match = @('(?s)^0\r?\n1\r?\n2\r?\nhi\r?\nhi') }
    @{ Name = 'thing_one_object_compartments'; Src = @'
init thing t
add 5 to t
add "x" to t
save "Gil" to field "name" of t
save 42 to field "age" of t
write item 0 of t and item 1 of t and field "name" of t and field "age" of t and size of t to console
write json_of t to console
init record r
save 1 to field "a" of r
write size of r to console
'@; Expect = @'
5 x Gil 42 2
{"name": "Gil", "age": 42, "items": [5, "x"]}
1
'@ }
    @{ Name = 'copy_of_with_block_changes_only_named_fields'; Src = @'
init thing x
save "Gil" to field "name" of x
save 1 to field "a" of x
save y as copy of x with:
    a = 2
    b = 3
write field "a" of x and field "a" of y and field "b" of y and field "name" of y to console
save z as copy of x with a = 9, b = 5
write field "a" of z and field "b" of z and field "a" of x to console
'@; Expect = @'
1 2 3 Gil
9 5 1
'@ }
    @{ Name = 'thing_list_with_and_value_is_item_0'; Src = @'
init thing thing_types as list with [text, bigdata, reference]
write size of thing_types and item 0 of thing_types and item 2 of thing_types to console
write value of thing_types to console
'@; Expect = @'
3 text reference
text
'@ }
    @{ Name = 'number_is_thing_with_item_0'; Src = @'
save 5 as x
write item 0 of x and size of x to console
for each n in x:
    write n to console
init thing t as list with 4
write t plus 1 to console
write item 0 of t plus x to console
'@; Expect = @'
5 1
5
5
9
'@ }
    @{ Name = 'thing_has_no_type'; Src = @'
init thing bla as text
'@; Error = 'Zeile 1.*keinen Typ'; NoTrace = $true }
    @{ Name = 'function_as_value_arrow'; Src = @'
double = n: n*2
add = a and b: a plus b
fn apply with f and x: f x
write double 4 and add 1 and 2 and apply double and 5 to console
save adam_brown as such
write adam_brown to console
'@; Expect = @'
8 3 10
Adam Brown
'@ }
    @{ Name = 'pkg_ui_cards_many_pairs_in_one_line'; Packages = @('ui'); Env = @{ ALBUS_WEB_REQUESTS = 'GET /' }; Src = @'
use ui
fn home: app "sights" then para "I see old stuff." then cards "Colosseum" and "Rome" and "Eiffel Tower" and "Paris" then heading "my list" then done
on path "/" do home
serve 0
'@; Match = @("<h3>Colosseum</h3><p class='muted'>Rome</p>", "<h3>Eiffel Tower</h3><p class='muted'>Paris</p>", '<h2>my list</h2>') }
    @{ Name = 'pkg_ui_param_not_escaped_twice'; Packages = @('ui'); Env = @{ ALBUS_WEB_REQUESTS = 'GET /?q=a<b>%26' }; Src = @'
use ui
fn home with q:
    app "t"
    card "Rom" and q
    done
on path "/" do home
serve 0
'@; Match = @("<p class='muted'>a&lt;b&gt;&amp;</p>") }
    @{ Name = 'pkg_ui_link_refuses_foreign_address'; Packages = @('ui'); Env = @{ ALBUS_WEB_REQUESTS = 'GET /' }; Src = @'
use ui
fn home:
    app "t"
    link "x" and "https://evil.example"
    done
on path "/" do home
serve 0
'@; Match = @('GET / -> 500') }
    @{ Name = 'db_insert_and_query_with_placeholders'; Src = @'
db_open ":memory:"
sql_run "CREATE TABLE u (id INTEGER PRIMARY KEY, name TEXT)" and ""
init list v
add "anna" to v
sql_run "INSERT INTO u (name) VALUES (?)" and v
sql_run "INSERT INTO u (name) VALUES (?)" and "bob'); DROP TABLE u;--"
init list rows
save sql_rows "SELECT name FROM u ORDER BY id" and "" as rows
write json_of rows
'@; Expect = '[{"name": "anna"}, {"name": "bob''); DROP TABLE u;--"}]' }
    @{ Name = 'db_needs_open_first'; Error = 'db_open'; NoTrace = $true; Src = @'
write sql_rows "SELECT 1" and ""
'@ }
    @{ Name = 'db_file_must_stay_in_project'; Error = 'nicht im Projektordner'; NoTrace = $true; Src = @'
db_open "../evil.db"
'@ }
    @{ Name = 'db_sql_error_is_albus_message'; Error = 'Datenbank'; NoTrace = $true; Src = @'
db_open ":memory:"
sql_run "SELEKT nonsense" and ""
'@ }
    @{ Name = 'db_name_check_blocks_injection'; Error = 'kein Name'; NoTrace = $true; Src = @'
write sql_name "users; DROP TABLE x"
'@ }
    @{ Name = 'password_hash_roundtrip'; Src = @'
init text h
save password_hash "geheim" as h
write password_ok "geheim" and h
write password_ok "falsch" and h
write password_ok "geheim" and "kaputt"
'@; Expect = "1`n0`n0" }
    @{ Name = 'password_hash_is_salted'; Src = @'
init text a
init text b
save password_hash "x" as a
save password_hash "x" as b
if a equal to b write "same" lest chaos write "different"
'@; Expect = 'different' }
    @{ Name = 'random_token_is_long_and_new'; Src = @'
init text a
init text b
save random_token as a
save random_token as b
if a equal to b write "same" lest chaos write "different"
'@; Expect = 'different' }
    @{ Name = 'pkg_auth_register_login_logout'; Packages = @('auth'); Src = @'
use auth
db_open ":memory:"
auth_setup
write join "1:" and register "a@x.de" and "geheim"
write join "2:" and register "a@x.de" and "geheim"
write join "3:" and register "" and "geheim"
write join "4:" and login "a@x.de" and "falsch"
write join "5:" and login "nobody@x.de" and "geheim"
write join "6:" and is_logged_in
write join "7:" and login "a@x.de" and "geheim"
write join "8:" and current_user
write join "9:" and is_logged_in
logout
write join "10:" and is_logged_in
'@; Expect = "1:`n2:email taken`n3:email missing`n4:wrong email or password`n5:wrong email or password`n6:0`n7:`n8:a@x.de`n9:1`n10:0" }
    @{ Name = 'pkg_auth_stores_only_a_hash'; Packages = @('auth'); Src = @'
use auth
db_open ":memory:"
auth_setup
register "a@x.de" and "geheim123"
for each row in sql_rows "SELECT pw FROM users" and "":
    write field "pw" of row
'@; Match = @('^pbkdf2\$200000\$') }
    @{ Name = 'pkg_i18n_language_fallbacks'; Packages = @('i18n'); Src = @'
use i18n
i18n_load """{"de": {"hello": "Hallo"}, "en": {"hello": "Hello", "bye": "Bye"}}"""
write t "hello"
language "de"
write t "hello"
write t "bye"
write t "unknown"
'@; Expect = "Hello`nHallo`nBye`nunknown" }
    @{ Name = 'example_notes_web'; File = 'examples/notes_web.alb'; Packages = @('ui', 'auth'); Env = @{ ALBUS_WEB_REQUESTS = 'GET /;POST /register?email=a@x.de&password=ge%26heim;POST /add?body=hello%3Cb%3E%26x;GET /;GET /logout;POST /login?email=a@x.de&password=ge%26heim;GET /;GET /logout;POST /login?email=a@x.de&password=wrong' }; Match = @('POST /register\S+ -> 303', "<li class='card'>hello&lt;b&gt;&amp;x</li>", "POST /login\?email=a@x.de&password=wrong -> 200", 'wrong email or password') }
    @{ Name = 'pkg_notes_private_per_user'; Packages = @('ui', 'auth'); Env = @{ ALBUS_WEB_REQUESTS = 'POST /register?email=a@x.de&password=pw1;POST /add?body=secret-of-a;GET /logout;POST /register?email=b@x.de&password=pw2;GET /' }; Src = @'
use ui
use auth
db_open ":memory:"
auth_setup
sql_run "CREATE TABLE notes (id INTEGER PRIMARY KEY, owner TEXT, body TEXT)" and ""
fn do_register with email, password:
    register email and password
    login email and password
    redirect "/"
fn add_note with body:
    init list v
    add current_user to v
    add body to v
    sql_run "INSERT INTO notes (owner, body) VALUES (?, ?)" and v
    redirect "/"
fn do_logout:
    logout
    redirect "/"
fn home:
    app "t"
    init list mine
    for each row in sql_rows "SELECT body FROM notes WHERE owner = ?" and current_user:
        add field "body" of row to mine
    items mine
    done
on path "/register" do do_register
on path "/add" do add_note
on path "/logout" do do_logout
on path "/" do home
serve 0
'@; Match = @('GET / -> 200') }
    @{ Name = 'example_shell_builtins'; File = 'examples/shell.alb'; Stdin = @('echo   hello    world', 'help', '', 'exit'); Match = @('\$ hello world', 'cd DIR, pwd, echo TEXT, help, exit') }
    @{ Name = 'example_shell_cd_and_pwd'; File = 'examples/shell.alb'; Stdin = @('cd examples', 'pwd', 'cd', 'exit'); Match = @('examples \$ .*examples\b') }
    @{ Name = 'example_shell_cd_error_stays_in_shell'; File = 'examples/shell.alb'; Stdin = @('cd /no/such/dir', 'echo still here', 'exit'); Match = @('cd: /no/such/dir', 'still here') }
    @{ Name = 'example_shell_runs_programs'; File = 'examples/shell.alb'; Stdin = @('python -c "print(6*7)"', 'exit'); Match = @('\b42\b') }
    @{ Name = 'example_polyshell_matches_cpp_polyshell'; File = 'examples/polyshell.alb'; Stdin = @('dry ls -la', 'dry rm -rf build', 'dry cp -r a b', 'dry mv a b', 'dry mkdir -p x/y', 'dry echo hello world', 'dry echo $HOME', 'dry head -n 5 f', 'dry tail -n 5 f', 'dry kill -9 123', 'dry sleep 2', 'dry export FOO=bar', 'dry cd /tmp && ls', 'dry cat a.txt | grep foo | wc -l', 'dry grep -n foo f', 'dry sort -r f', 'dry whoami', 'exit'); Expect = @'
polyshell>   -> Get-ChildItem -Force | Format-Table -AutoSize
polyshell>   -> Remove-Item -Recurse -Force "build"
polyshell>   -> Copy-Item -Recurse "a" "b"
polyshell>   -> Move-Item "a" "b"
polyshell>   -> New-Item -ItemType Directory -Force -Path "x/y" | Out-Null
polyshell>   -> Write-Output "hello world"
polyshell>   -> Write-Output $env:HOME
polyshell>   -> Get-Content "f" -TotalCount 5
polyshell>   -> Get-Content "f" -Tail 5
polyshell>   -> Stop-Process -Force -Id "123"
polyshell>   -> Start-Sleep -Seconds "2"
polyshell>   -> $env:FOO = "bar"
polyshell>   -> Set-Location "/tmp" && Get-ChildItem -Name
polyshell>   -> Get-Content "a.txt" | Select-String -Pattern "foo" -CaseSensitive | Measure-Object -Line | Select-Object -ExpandProperty Lines
polyshell>   -> Select-String -Pattern "foo" -CaseSensitive -Path "f" | ForEach-Object { "$($_.LineNumber):$($_.Line)" }
polyshell>   -> Get-Content "f" | Sort-Object -Descending
polyshell>   -> whoami
polyshell> 
'@ }
    @{ Name = 'example_polyshell_runs_translated'; File = 'examples/polyshell.alb'; Stdin = @('echo hello world', 'pwd', 'exit'); Match = @('hello world', 'albus-test') }
    @{ Name = 'loop_limit_with_counter'; Src = @'
fn count_up with limit:
    loop limit with n:
        up n
        write n to console
exec count_up 3
loop 2 with k:
    up k
    write k to console
'@; Expect = "1`n2`n3`n1`n2" }
    @{ Name = 'block_in_one_line'; Src = @'
fn bla: for 3 with n: write n to console
exec bla
fn two with a: loop a with k: up k
exec two 2
write "a: b" to console
for 2: write "x" to console
'@; Expect = "0`n1`n2`na: b`nx`nx" }
    @{ Name = 'builtin_text_pieces'; Src = @'
write part_of "a|b|c" and "|" and 2
write parts_in "a|b|c" and "|"
write before_of "k=v=w" and "="
write after_of "k=v=w" and "="
write starts_with "-rf" and "-"
store_file "hi" and "t.out"
write load "t.out"
'@; Expect = "b`n3`nk`nv=w`nyes`nhi" }
    @{ Name = 'word_of_and_rest_of'; Src = @'
write word_of "a  bb   ccc" and 2
write rest_of "a  bb   ccc" and 2
write join "[" and join word_of "a" and 3 and "]"
'@; Expect = "bb`nbb ccc`n[]" }
    @{ Name = 'pkg_resolves_albus_packages_upwards'; Src = @'
use hello
write greet
'@; Setup = @{ 'albus_packages/hello/albus.json' = '{"name":"hello","version":"1.0.0","main":"start.alb"}'; 'albus_packages/hello/start.alb' = 'fn greet:
    "hello from a package"' }; Expect = 'hello from a package' }
    @{ Name = 'pkg_single_file_package'; Src = @'
use tiny
write tiny_name
'@; Setup = @{ 'albus_packages/tiny.alb' = 'init text tiny_name
save "tiny" as tiny_name' }; Expect = 'tiny' }
    @{ Name = 'pkg_dependency_of_a_package'; Src = @'
use outer
write outer_value
'@; Setup = @{ 'albus_packages/outer/main.alb' = 'use inner
init text outer_value
save inner_value as outer_value'; 'albus_packages/inner/main.alb' = 'init text inner_value
save "deep" as inner_value' }; Expect = 'deep' }
    @{ Name = 'pkg_name_cannot_leave_folder'; NoTrace = $true; Src = @'
use ../secret
'@; Error = 'kein Paketname' }
    @{ Name = 'pkg_unknown_package_names_places'; NoTrace = $true; Src = @'
use nothing_here
'@; Error = "Paket oder Bibliothek 'nothing_here' gibt es nicht" }
    @{ Name = 'pkg_main_cannot_point_outside'; NoTrace = $true; Src = @'
use evil
'@; Setup = @{ 'albus_packages/evil/albus.json' = '{"name":"evil","version":"1.0.0","main":"../../case.alb"}' }; Error = 'gibt es nicht' }
    @{ Name = 'web_guestbook_example'; File = 'examples/guestbook.alb'; Env = @{ ALBUS_WEB_REQUESTS = 'POST /add?text=one;GET /nope' }; Expect = @'
POST /add?text=one -> 303 /
GET /nope -> 404
404 not found
'@ }
    # ---------------- Runde 8 [vorläufig]: Texte mit ", mehrzeilige Texte, fill ----------------
    @{ Name = 'string_escapes'; Src = @'
save "say \"hi\" \\ a\nb and C:\dir" as q
write q to console
write "x" and "//not a comment" # real comment
'@; Expect = @'
say "hi" \ a
b and C:\dir
x //not a comment
'@ }
    @{ Name = 'string_multiline_dedent'; Src = @'
save """
    <p class="a">one</p>
      two # still text
    // still text
    """ as t
write t to console
write size of t to console
write "next" to console
'@; Expect = @'
<p class="a">one</p>
  two # still text
// still text
3
next
'@ }
    @{ Name = 'string_unterminated_has_line'; Src = "write `"ok`" to console`nwrite `"oops to console"; Error = 'Zeile 2.*nie geschlossen'; NoTrace = $true }
    @{ Name = 'string_multiline_unterminated_has_line'; Src = "write 1 to console`nsave `"`"`" as t`nabc"; Error = 'Zeile 2.*nie geschlossen'; NoTrace = $true }
    @{ Name = 'fill_escapes_by_default'; Src = @'
save "a <b> & c" as title
save "<i>ok</i>" as body
write fill "<h1>{title}</h1><p>{!body}</p> p{color:red} {unknown_css:1}" to console
'@; Expect = '<h1>a &lt;b&gt; &amp; c</h1><p><i>ok</i></p> p{color:red} {unknown_css:1}' }
    @{ Name = 'fill_unknown_name_is_error'; Src = 'write fill "{nobody}" to console'; Error = 'Zeile 1.*nobody'; NoTrace = $true }

    # ---------------- Runde 8: for each, break, Zeile in bigtext ----------------
    @{ Name = 'for_each_text_lines'; Src = @'
init text t
add "one" to t
add "two" to t
for each w in t:
    write "got" and w to console
write "done" to console
'@; Expect = @'
got one
got two
done
'@ }
    @{ Name = 'for_each_bigdata_and_break'; Src = @'
init bigdata d
add 4 to d
add 5 to d
add 6 to d
for each n in d:
    if n equal 6 do break
    write n to console
write "after" to console
'@; Expect = @'
4
5
after
'@ }
    @{ Name = 'for_each_in_function_cancel_inside'; Src = @'
fn find with items:
    for each n in items:
        if n equal 5 cancel n
    0
init bigdata d
add 4 to d
add 5 to d
write find d to console
init bigdata e
add 1 to e
write find e to console
'@; Expect = "5`n0" }
    @{ Name = 'cancel_without_value_and_top_level'; Src = @'
fn f with n:
    if n lt 0 cancel
    write "positive" to console
f -1
f 1
cancel
'@; Error = 'cancel gehört in eine Funktion'; Expect = 'positive' }
    @{ Name = 'for_times_repeats'; Src = @'
save 3 as limit
for limit:
    write "hi" to console
for 2 plus 1:
    write "x" to console
for 0:
    write "never" to console
'@; Expect = "hi`nhi`nhi`nx`nx`nx" }
    @{ Name = 'for_times_break_and_text'; Src = @'
fn f:
    for 5:
        write "a" to console
        break
    write "b" to console
f
for "a":
    write "x" to console
'@; Error = 'Zeile 7'; Expect = "a`nb" }
    @{ Name = 'break_in_loop_until'; Src = @'
fn run:
    init counter n
    loop until n equals 100:
        up n
        if n equal 3 do break
    write n to console
exec run
'@; Expect = '3' }
    @{ Name = 'break_outside_loop_is_error'; Src = "write 1 to console`nbreak"; Error = 'Zeile 2.*break'; NoTrace = $true }
    @{ Name = 'break_in_called_function_not_in_callers_loop'; Src = @'
fn stop:
    break
init bigdata d
add 1 to d
for each n in d:
    exec stop
'@; Error = 'Zeile 2.*break'; NoTrace = $true }
    @{ Name = 'for_each_bad_form'; Src = 'for each x of y:'; Error = 'Zeile 1.*for each NAME in'; NoTrace = $true }
    @{ Name = 'save_line_of_text'; Src = @'
init text t
add "a" to t
add "b" to t
add "c" to t
save "B" to line 1 of t
write bigtext t to console
write line 1 of t and size of t to console
'@; Expect = @'
a
B
c
B 3
'@ }
    @{ Name = 'save_line_of_text_out_of_range'; Src = "save `"a`" as t`nsave `"x`" to line 3 of t"; Error = 'Zeile 2.*line 3'; NoTrace = $true }

    # ---------------- Runde 8: Rechnen mit Wörtern dazwischen ----------------
    @{ Name = 'math_infix_precedence'; Src = @'
write 2 plus 3 times 4 to console
write plus 2 and times 3 and 4 to console
save 10 minus 4 minus 3 as n
write n to console
write 8 over 2 times 3 to console
save 5 as a
write a plus 1 times a to console
write sqrt 16 plus 1 to console
'@; Expect = @'
14
14
3
12
10
5.0
'@ }

    # ---------------- Runde 8: use "datei.alb" ----------------
    @{ Name = 'use_own_file'; Setup = @{ 'helper.alb' = "fn hi with who:`n    join `"hi `" and who`n" }; Src = @'
use "helper.alb"
write hi "Ann" to console
'@; Expect = 'hi Ann' }
    @{ Name = 'use_own_file_once_and_nested_relative'; Setup = @{
        'sub/a.alb' = "use `"b.alb`"`nuse `"../sub/b.alb`"`nfn a:`n    b`n"
        'sub/b.alb' = "fn b:`n    `"from b`"`n" }; Src = @'
use "sub/a.alb"
use "sub/b.alb"
write a to console
'@; Expect = 'from b' }
    @{ Name = 'use_own_file_cycle_is_fine'; Setup = @{ 'x.alb' = "use `"case.alb`"`nfn x:`n    1`n" }; Src = @'
use "x.alb"
write x to console
'@; Expect = '1' }
    @{ Name = 'use_own_file_missing_has_line'; Src = "write 1 to console`nuse `"nofile.alb`""; Error = 'Zeile 2.*nofile\.alb'; NoTrace = $true }
    @{ Name = 'use_own_file_error_names_file'; Setup = @{ 'bad.alb' = "write 1 to console`nfn broken:`n    write`n" }; Src = 'use "bad.alb"'; Error = 'Zeile 3 in bad\.alb'; NoTrace = $true }
    # ---------------- Runde 8: Fehlermeldungen mit Zeilennummer ----------------
    @{ Name = 'err_unknown_name_line'; Src = "write 1 to console`nwrite foo to console"; Error = 'Zeile 2.*foo'; NoTrace = $true }
    @{ Name = 'err_missing_to_line'; Src = "save 1 as x`nwrite x console"; Error = 'Zeile 2'; NoTrace = $true }
    @{ Name = 'err_inside_fn_line'; Src = "fn f:`n    write nope to console`nexec f"; Error = 'Zeile 2.*nope'; NoTrace = $true }
    @{ Name = 'err_unknown_fn_line'; Src = 'exec gibtsnicht'; Error = 'Zeile 1.*gibtsnicht'; NoTrace = $true }
    @{ Name = 'err_if_without_do_line'; Src = 'if 1 equal 1 do'; Error = 'Zeile 1.*do'; NoTrace = $true }
    @{ Name = 'wait_then_continue'; Src = "wait 0.1`nwrite `"ok`" to console"; Expect = 'ok' }
    @{ Name = 'wait_rejects_text'; Src = 'wait "lang"'; Error = 'Zeile 1.*wait' ; NoTrace = $true }
    @{ Name = 'send_without_connect'; Src = 'send "F"'; Error = 'Zeile 1.*connect'; NoTrace = $true }
    @{ Name = 'connect_refused_names_line'; Src = 'connect "127.0.0.1:1"'; Error = 'Zeile 1.*klappt nicht'; NoTrace = $true }
    @{ Name = 'sim_car_drives_and_turns'; Src = @'
use cube3d
save 1 as view_width
save 1 as view_height
load_level "examples/cube3d/level1.txt"
connect "sim"
send "F"
wait 1
send "S"
write player_x and player_y to console
send "R"
wait 1
write player_angle to console
send "F"
wait 20
write player_x and player_y to console
'@; Expect = @'
%
2.5 3.5
#
0.0
@
8.78 3.5
'@ }
    @{ Name = 'sim_car_needs_level'; Src = 'connect "sim"'; Error = 'Zeile 1.*load_level'; NoTrace = $true }
    @{ Name = 'sim_car_rejects_unknown_command'; Src = "use cube3d`nload_level `"examples/cube3d/level1.txt`"`nconnect `"sim`"`nsend `"X`""; Error = 'Zeile 4.*kennt F, B, L, R'; NoTrace = $true }
    @{ Name = 'err_loop_without_equals_line'; Src = "loop until:`n    write 1 to console"; Error = 'Zeile 1.*equals'; NoTrace = $true }
    @{ Name = 'err_item_out_of_range_line'; Src = "init bigdata d`nwrite item 5 of d to console"; Error = 'Zeile 2.*item 5'; NoTrace = $true }
    @{ Name = 'err_missing_file_line'; Src = "write 1 to console`nload `"nix.txt`""; Error = 'Zeile 2.*nix\.txt'; NoTrace = $true }
    # ---------------- Runde 8: Web Teil 2 (dynamische Pfade, JSON, Cookies, Sitzungen) ----------------
    @{ Name = 'web_dynamic_path'; Env = @{ ALBUS_WEB_REQUESTS = 'GET /user/5;GET /user/a%3Cb%3E;GET /user/me;GET /user/;GET /user/5/x' }; Src = @'
fn me:
    "me page"
fn user with id:
    fill "<p>user {!id}</p>"
on path "/user/:id" do user
on path "/user/me" do me
serve 0
'@; Expect = @'
GET /user/5 -> 200
<p>user 5</p>
GET /user/a%3Cb%3E -> 200
<p>user a&lt;b&gt;</p>
GET /user/me -> 200
me page
GET /user/ -> 404
404 not found
GET /user/5/x -> 404
404 not found
'@ }
    @{ Name = 'web_path_value_beats_query'; Env = @{ ALBUS_WEB_REQUESTS = 'GET /user/5?id=99' }; Src = @'
fn user with id:
    id
on path "/user/:id" do user
serve 0
'@; Expect = @'
GET /user/5?id=99 -> 200
5
'@ }
    @{ Name = 'web_json_response'; Env = @{ ALBUS_WEB_REQUESTS = 'GET /api?name=Ann' }; Src = @'
fn api with name:
    init record r
    save name to field "name" of r
    save 3 to field "n" of r
    init list l
    add "a" to l
    add 2 to l
    save l to field "items" of r
    json_of r
on path "/api" do api
serve 0
'@; Expect = @'
GET /api?name=Ann -> 200 [json]
{"name": "Ann", "n": 3, "items": ["a", 2]}
'@ }
    @{ Name = 'json_from_and_files'; Src = @'
save json_from "{\"a\": {\"b\": [1, \"x\"]}, \"n\": null}" as j
save field "a" of j as a
save field "b" of a as b
write item 1 of b and size of b to console
write field "n" of j to console
write field "missing" of j to console
save json_of j to "out.json"
write json_of json_from load "out.json" to console
'@; Expect = @'
x 2


{"a": {"b": [1, "x"]}, "n": ""}
'@ }
    @{ Name = 'json_from_bad_has_line'; Src = "write 1 to console`nwrite json_from `"{nope`" to console"; Error = 'Zeile 2.*kein gültiges JSON'; NoTrace = $true }
    @{ Name = 'web_session_and_cookie'; Env = @{ ALBUS_WEB_REQUESTS = 'GET /who;GET /login?name=Ann;GET /who;GET /theme;GET /out;GET /who;GET /theme' }; Src = @'
fn who:
    save session_get "name" as n
    fill "who: [{n}]"
fn login with name:
    session_set "name" and name
    set_cookie "theme" and "dark mode;x"
    fill "in {name}"
fn theme:
    cookie "theme"
fn out:
    session_clear
    "bye"
on path "/who" do who
on path "/login" do login
on path "/theme" do theme
on path "/out" do out
serve 0
'@; Expect = @'
GET /who -> 200
who: []
GET /login?name=Ann -> 200
in Ann
GET /who -> 200
who: [Ann]
GET /theme -> 200
dark mode;x
GET /out -> 200
bye
GET /who -> 200
who: []
GET /theme -> 200
dark mode;x
'@ }

    # ---------------- languages (#lang de / fr) ----------------
    @{ Name = 'lang_de_example'; File = 'examples/hallo.de.alb'; Expect = "Hallo Welt, wenn und fuer bleiben Text`n10`nx`nx`nx`n7`n8" }
    @{ Name = 'lang_fr_example'; File = 'examples/salut.fr.alb'; Expect = "Salut le monde, si et pour restent du texte`n10`nx`nx`nx`n7`n8" }
    @{ Name = 'lang_es_example'; File = 'examples/hola.es.alb'; Expect = "Hola mundo, si y para siguen siendo texto`n10`nx`nx`nx`n7`n8" }
    @{ Name = 'lang_pt_example'; File = 'examples/ola.pt.alb'; Expect = "Ola mundo, se e para continuam texto`n10`nx`nx`nx`n7`n8" }
    @{ Name = 'lang_unknown'; Src = "#lang xx`nschreibe 1"; Error = 'Sprache .xx. kenne ich nicht'; NoTrace = $true }
    @{ Name = 'lang_de_umlaut_ascii'; Src = "#lang de`nspeichere 4 als gr`u{fc}n`nschreibe gruen"; Expect = '4' }

    @{ Name = 'lang_error_fr'; Src = "#lang fr`nécris 1 vers console`nwait 99999"; Error = 'Ligne 3.*wait prend des secondes'; NoTrace = $true }
    @{ Name = 'lang_error_es'; Src = "#lang es`nwait 99999"; Error = 'Línea 2.*wait toma segundos'; NoTrace = $true }
    @{ Name = 'lang_error_pt'; Src = "#lang pt`nwait 99999"; Error = 'Linha 2.*wait aceita segundos'; NoTrace = $true }
    @{ Name = 'lang_error_de_stays'; Src = "#lang de`nwait 99999"; Error = 'Zeile 2.*wait nimmt Sekunden'; NoTrace = $true }
    @{ Name = 'lang_hint_wrong_lang'; Src = "schreibe 1 zu konsole`nspeichere 4 als x"; Error = "Tipp: das sieht nach Deutsch aus.*#lang de"; NoTrace = $true }

    # ---------------- Typ bleibt fest ----------------
    @{ Name = 'type_number_stays'; Src = "save 5 as x`nsave `"a`" as x"; Error = 'Zeile 2.*Zahl.*bleibt'; NoTrace = $true }
    @{ Name = 'type_init_text_rejects_number'; Src = "init text s`nsave 5 as s"; Error = 'Zeile 2.*Text.*bleibt'; NoTrace = $true }
    @{ Name = 'type_number_text_becomes_number'; Src = "save 1 as n`nsave `"7`" as n`nwrite n plus 1 to console"; Expect = '8' }
    @{ Name = 'type_thing_single_takes_item0'; Src = "init thing t as list with 1`nsave 9 as t`nwrite item 0 of t to console"; Expect = '9' }
    @{ Name = 'type_thing_many_needs_item'; Src = "init thing t as list with 1, 2`nsave 9 as t"; Error = 'Zeile 2.*2 Einträgen.*item'; NoTrace = $true }
    @{ Name = 'type_init_may_redeclare'; Src = "init text s`ninit counter s`nwrite s to console"; Expect = '0' }
)
