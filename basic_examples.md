# albus – Basis-Beispiele

Der Code, den Gilbert vorgegeben hat. Hier im Originalwortlaut, so wie er ihn diktiert hat.

## load_file

```
#load_file
#def
fn load_file with fname:
    buffer from load fname
#use
save load_file level.txt as level
```

## say_text

```
#say_text
fn say_text with text:
    write text to console

say_text "bla"
```

## texteditor

```
#texteditor

Prog albus_texteditor:
    Init text total_text
    Init text exit as such as exit()
    fn r_cinput:
        text from cinput
    fn a_cinput:
        add r_cinput to total_text lest be exit
    fn show_total_text:
        write bigtext total_text to console
    fn run:
        loop a_cinput and show_total_text
    Exec run
```

## Hinweis

Die lauffähigen Fassungen (alles klein geschrieben, `"level.txt"` in Anführungszeichen) liegen in `examples\`: `hello.alb`, `load.alb`, `texteditor.alb`.

# albus text editor komplett versuch:

```
#texteditor

prog albus_texteditor:
    init text total_text
    init text exit as such as exit()
    init cursor cursor at 0,0
    fn r_cinput with cursor:
        text from cinput
    fn a_cinput:
        add r_cinput cursor to total_text lest be exit
    fn show_total_text with cursor:
        write bigtext total_text to console
    fn run:
        loop a_cinput and show_total_text
    exec run
```

# add

fn add value target:
	set target plus value

# compare

fn compare a and b:
	if a lt b "lt" lest a equal b "equal" lest chaos "mt"

# if?
if a lt b X lest a equal b Y lest a mt b Z
lt is shorthand for less than, mt for more than
