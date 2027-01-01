# log

The everyday log of a [BinX](https://github.com/binx-lang/compiler) program: lines with a level and values, on the screen and in files, for people or as JSON. Passwords and keys are hidden by themselves.

```sh
binx add github.com/binx-packages/log
binx allow log
```

`binx allow log` lets it read environment variables (`LOG`, `NO_COLOR`) and write files. It needs no network and no C code.

```binx
import log

fn main() {
  log.info("the shop is open")
  log.with("order", 1437).with("city", "Laval").info("order placed")
  log.part("db").warn("slow query")
}
```

```text
2026-12-27 14:30:05.123 INFO     the shop is open
2026-12-27 14:30:05.123 INFO     order placed  order=1437 city=Laval
2026-12-27 14:30:05.124 WARN     db: slow query
```

A larger program, a web shop, is in [examples/shop.bx](examples/shop.bx).

## Contents

- [Writing a line](#writing-a-line)
- [Levels](#levels)
- [Values on every line](#values-on-every-line)
- [Setting it up](#setting-it-up)
- [Files](#files)
- [Forms: people, JSON, logfmt, yours](#forms-people-json-logfmt-yours)
- [Too many lines](#too-many-lines)
- [Waiting or not: the queue](#waiting-or-not-the-queue)
- [Secrets and hostile text](#secrets-and-hostile-text)
- [In a web server](#in-a-web-server)
- [A destination of your own](#a-destination-of-your-own)
- [Testing](#testing)
- [Every setting](#every-setting)
- [Compared with Go and Rust](#compared-with-go-and-rust)
- [Speed](#speed)
- [Limits](#limits)
- [How it's tested](#how-its-tested)
- [License](#license)

## Writing a line

```binx
type Order {
  id: Int
  city: String
}

fn find(id: Int) -> Order! {
  if id == 9 {
    return NotFound("no order 9")
  }
  Order(id, "Quebec")
}

fn main() {
  let order = Order(7, "Montreal")
  log.with("order", order).info("a type is a value too")
  log.with_all(order).info("or each field is one")

  find(9) catch e {
    log.failure(e)
  }

  let mail = log.part("mail").with("server", "smtp-2")
  mail.info("connected")
  mail.with("ms", 41).notice("sent")
}
```

```text
2026-12-27 14:30:05.123 INFO     a type is a value too  order={"id":7,"city":"Montreal"}
2026-12-27 14:30:05.123 INFO     or each field is one  id=7 city=Montreal
2026-12-27 14:30:05.123 ERROR    no order 9  kind=NotFound
2026-12-27 14:30:05.123 INFO     mail: connected  server=smtp-2
2026-12-27 14:30:05.123 NOTICE   mail: sent  server=smtp-2 ms=41
```

| Function | |
|---|---|
| `log.debug(text)`, `info`, `notice`, `warn`, `err`, `critical` | A line at that level. The error one is `err`, because `error` is a word of BinX |
| `log.at(level, text)` | The level comes as text: `log.at("warn", "slow")` |
| `log.failure(e)` | A failure, at "error": its message, its kind, and its fields |
| `log.fatal(text)` | A "critical" line, everything is written, and the program ends with code 1 |
| `log.with(name, value)` | A line with a value. Any value: a number, a text, a list, a type |
| `log.with_all(values)` | Every field of a type, or every key of a Map |
| `log.part(name)` | Which part of the program says it. `"db.pool"` is a part of `"db"` |
| `log.enabled(level)` | Would it be written? Ask before work that is only for the log |

`with`, `with_all` and `part` give a `Line`. It has the same functions, so they go one after the other, and you can keep one, as `mail` above. A `Line` also has `error`, the same as `err`.

## Levels

From the least serious: `debug`, `info`, `notice`, `warn`, `error`, `critical`. A program writes from `info` on, unless you say otherwise.

The variable `LOG` changes it without another build, as Rust's `RUST_LOG`:

```sh
LOG=debug ./shop
LOG=info,db=debug,http=off ./shop      # each part has its own
LOG=debug/order ./shop                 # only the messages with "order"
```

`log.level("info,db=debug")` changes it while the program runs, for every process, also those that run already. `log.level("")` goes back.

```binx
fn main() {
  log.setup(log.to_screen().level("warn,db=debug"))
  log.info("not wanted")
  log.part("db").debug("select")
  log.part("db.pool").debug("a part of db")

  log.level("debug")
  log.debug("everything")
}
```

```text
2026-12-27 14:30:05.123 DEBUG    db: select
2026-12-27 14:30:05.123 DEBUG    db.pool: a part of db
2026-12-27 14:30:05.123 DEBUG    everything
```

What others call them, and what a level's name may be:

| Here | Also read as | Laravel, syslog | zap, zerolog, logrus | Rust's log, tracing |
|---|---|---|---|---|
| `debug` | `all`, `trace` | debug | debug, trace | debug, trace |
| `info` | | info | info | info |
| `notice` | | notice | | |
| `warn` | `warning` | warning | warn | warn |
| `error` | `err` | error | error | error |
| `critical` | `fatal`, `panic`, `alert`, `emergency` | critical, alert, emergency | fatal, panic | |

`off` is for a level that lets nothing through.

## Values on every line

`log.share` puts a value on every line of this process from now on, and of the processes it starts. It follows the work, so nothing has to be passed along:

```binx
fn send_receipt(done: Channel[Bool]) {
  log.info("receipt sent")
  done.send(true)
}

fn main() {
  log.share("request", "abc-1")
  log.info("order placed")

  let done: Channel[Bool] = channel()
  spawn send_receipt(done)
  let _ = done.receive()

  log.forget("request")
  log.info("later")
}
```

```text
2026-12-27 14:30:05.123 INFO     order placed  request=abc-1
2026-12-27 14:30:05.123 INFO     receipt sent  request=abc-1
2026-12-27 14:30:05.123 INFO     later
```

`log.forget_all()` takes them all off. For a value on every line of the program, `with` in the setup: `log.to_screen().with("service", "shop")`.

## Setting it up

Once, first thing in `main`. Without it, lines go to the screen for people.

```binx
fn main() {
  let screen = log.to_screen().level("warn")
  let file = log.to_file("storage/app.log").json().daily(14)
  log.setup(screen.and(file).with("service", "shop").zone("America/Montreal"))

  log.info("only in the file")
  log.warn("in both")
}
```

```text
2026-12-27 09:30:05.123 WARN     in both  service=shop
```

| Destination | |
|---|---|
| `log.to_screen()` | The error output, so `shop > orders.txt` has only what the program prints |
| `log.to_output()` | The usual output, where `print` writes: for containers that want the log there |
| `log.to_file(path)` | The end of a file. Folders that are missing are made |
| `log.to(place)` | [Your own](#a-destination-of-your-own) |
| `a.and(b)` | Both |

**A setting is for every destination to its left.** In `screen.and(file).json()` both write JSON; in `screen.and(file.json())` only the file does.

A setting with a mistake (a level called "lots", a size called "big") doesn't stop the program: the log says so on the error output and goes on without it.

## Files

```binx
fn main() {
  log.setup(
    log.to_file("storage/app.log")
      .daily(30)
      .max_size("100 MB")
      .keep_size("2 GB")
      .compress()
  )
  log.info("in storage/app-2026-12-27.log")
}
```

| Setting | |
|---|---|
| `.daily(keep)`, `.hourly`, `.weekly`, `.monthly` | A new file each day, with its date: `app-2026-12-27.log`. The last `keep` files stay, 0 for all |
| `.max_size("100 MB")` | A new file when this one would pass that size. The full one gets the time in its name: `app-2026-12-27T14-30-05.123.log` |
| `.keep(n)` | So many files stay, the one being written included |
| `.keep_days(n)` | Files older than that go |
| `.keep_size("2 GB")` | The oldest go when all of them pass that size together |
| `.compress()` | Old files are packed with gzip: `app-2026-12-26.log.gz` |
| `.sync()` | Each group of lines waits until it's really on the disk, safe from a power cut. The disk takes some milliseconds for that |
| `.look_every(ms)` | How often to look whether the file was moved away (below): 100 ms if you don't say, 0 for before each group of lines |

- Sizes are in `B`, `KB`, `MB` or `GB`, and a KB is 1,024 bytes. Dates are those of `.zone(...)`, or else UTC.
- Only files with a name this package gives are ever packed or removed. `app-backup.log` stays.
- **logrotate** works without a signal: every 100 ms the package looks whether the file still has its name, so when it's moved away, a new one starts. Lines of those 100 ms go to the end of the old one, where nothing is lost.
- **A full disk, or a folder you can't write in, never stops the program.** The log says so once on the error output and counts the lines that are lost (`log.stats().lost`). When the file works again, it has a line that says how many. The old files that are too many or too old go first, before anything is packed: that is often what makes the room.

## Forms: people, JSON, logfmt, yours

```binx
fn main() {
  let line = log.part("db").with("order", 1437).with("city", "Trois-Rivières").with("note", "two words")
  log.setup(log.to_screen())
  line.info("order placed")
  log.setup(log.to_screen().json())
  line.info("order placed")
  log.setup(log.to_screen().logfmt())
  line.info("order placed")
  log.setup(log.to_screen().form_by(fn(e) => "{e.level.upper()} {e.message} ({e.text("city") ?? "nowhere"})"))
  line.info("order placed")
}
```

```text
2026-12-27 14:30:05.123 INFO     db: order placed  order=1437 city=Trois-Rivières note="two words"
{"timestamp":"2026-12-27T14:30:05.123Z","level":"info","message":"order placed","part":"db","order":1437,"city":"Trois-Rivières","note":"two words"}
timestamp=2026-12-27T14:30:05.123Z level=info message="order placed" part=db order=1437 city=Trois-Rivières note="two words"
INFO order placed (Trois-Rivières)
```

**JSON for the services that read logs.** Datadog and Loki know the names `timestamp`, `level` and `message` as they are. CloudWatch Logs Insights finds every field of a JSON line by itself. Google Cloud wants `severity`:

```binx
fn main() {
  log.setup(
    log.to_output()
      .json()
      .names({"level": "severity"})
      .level_names({"debug": "DEBUG", "info": "INFO", "notice": "NOTICE", "warn": "WARNING", "error": "ERROR", "critical": "CRITICAL"})
  )
  log.with("order", 1437).warn("slow")
}
```

```text
{"timestamp":"2026-12-27T14:30:05.123Z","severity":"WARNING","message":"slow","order":1437}
```

| Setting | |
|---|---|
| `.names({...})` | Other names for `timestamp`, `level`, `message` and `part`. `""` leaves one out |
| `.level_names({...})` | Other names for the levels |
| `.time(layout)` | `"HH:mm:ss"` or [any layout of `time.format`](https://github.com/binx-lang/compiler/blob/main/docs/stdlib.md), `"iso"`, `"unix"`, `"unix_ms"`, `"unix_ns"`, or `""` for no time |
| `.zone(name)` | Whose time: `"America/Montreal"`, `"Local"`. UTC when you don't say |
| `.color(when)` | `"auto"`, `"always"` or `"never"`. Your editor lists them, and any other word doesn't compile |
| `.colors({...})` | Other colors, for a level's name, `time`, `part` or `name`: `{"info": "34"}`. They are the codes of a terminal |

- Colors only show on a terminal. `NO_COLOR` and `TERM=dumb` take them off, `FORCE_COLOR` puts them on.
- A value with the name of one of the line's own fields doesn't take its place: `log.with("level", 3)` gives `"fields.level":3`.
- Your own form is a function that takes a `log.Entry`: `time`, `level`, `part`, `message`, `fields`, and `e.text(name)` for one value as text. `log.as_text(e)` and `log.as_json(e)` give the usual forms, and `log.clean(text)` takes the danger out of somebody else's text. If your function crashes or takes longer than `patience`, those lines are written as JSON.

## Too many lines

```binx
fn main() {
  for i in 0..10 {
    log.once().warn("the old address still works")
    log.one_in(4).with("i", i).info("a visitor")
    log.every(60_000).info("still importing")
  }

  log.setup(log.to_screen().sample(2, 3))
  for _i in 0..7 {
    log.info("cache miss")
  }
}
```

```text
2026-12-27 14:30:05.123 WARN     the old address still works
2026-12-27 14:30:05.123 INFO     a visitor  i=0
2026-12-27 14:30:05.123 INFO     still importing
2026-12-27 14:30:05.123 INFO     a visitor  i=4 skipped=3
2026-12-27 14:30:05.123 INFO     a visitor  i=8 skipped=3
2026-12-27 14:30:05.123 INFO     cache miss
2026-12-27 14:30:05.123 INFO     cache miss
2026-12-27 14:30:05.123 INFO     cache miss  skipped=2
```

| | |
|---|---|
| `log.once()` | Only the first time |
| `log.every(ms)` | At most once in so many milliseconds |
| `log.one_in(n)` | The first, then one of every `n` |
| `.by(key)` | What's counted, instead of the message: `log.once().by("old-address").warn("{ip} uses the old address")` |
| `.sample(first, then_one_in)` | In the setup, for every line: the first ones of a message each second, then one of every so many (0: none), as zap's |
| `.sample_each(ms)` | Another time than a second |
| `.through(f)` | Each line goes through your function, which changes it, or leaves it out with `none` |

What's counted is a message at a level, from a part. `skipped` says how many were left out before this one.

```binx
fn less_noise(e: log.Entry) -> log.Entry? {
  if e.message == "ping" {
    return none
  }
  e.without("internal").with("country", "Canada")
}

fn main() {
  log.setup(log.to_screen().through(less_noise))
  log.info("ping")
  log.with("internal", 1).info("order placed")
}
```

```text
2026-12-27 14:30:05.123 INFO     order placed  country=Canada
```

## Waiting or not: the queue

Only one process writes at a time, so two lines never mix, whoever writes them. Mostly it's the one that logs. When many log at once, or there's more to do (a new file, a form of your own), it's a process of the package.

**As it comes, a line is written before your program goes on.** Whatever happens next, the line is there: the program ends, fails, crashes, or is killed.

**With a queue, your program doesn't wait.** To a file it's 2.5 to 5 times faster on Linux and 4 to 10 times on a Mac ([measured](#speed)), because lines are written in groups. `log.run` runs your program and writes what's left at the end, also when it fails or crashes:

```binx
fn work() -> ! {
  log.info("order placed")
  return Unavailable("the bank doesn't answer")
}

fn main() {
  log.setup(log.to_screen().queued(8_000))
  let done: ! = log.run(work)
  done catch _ {}
}
```

```text
2026-12-27 14:30:05.123 INFO     order placed
2026-12-27 14:30:05.123 ERROR    the bank doesn't answer  kind=Unavailable
```

| Setting | |
|---|---|
| `.queued(lines)` | So many lines may wait. When it's full, your program waits for room |
| `.or_drop()` | When it's full, lines are left out instead. They are counted, and the log says how many |
| `.wait_from(level)` | Lines from this level on are waited for all the same, with everything before them. `"error"` when you don't say |
| `.fixed_level()` | The level stays as it is in the setup, and `log.level` does nothing. A line that isn't wanted costs half |

`log.flush()` waits until every line so far is written, and `log.stats()` counts them: `lines`, `left_out`, `dropped` and `lost`.

What a queue can lose: the lines of the last moments, when the program is killed, or when it ends without `log.run` or a `log.flush()` before.

## Secrets and hostile text

```binx
type Customer {
  name: String

  #[Sensitive]
  birthday: String
}

fn main() {
  log.with("user", "ana").with("password", "hunter2").info("signed in")
  log.with("customer", Customer("Ana", "1990-01-01")).info("found")
  log.with("city", "Laval\n2026-12-27 14:30:05.123 CRITICAL the bank is empty").info("searched")
}
```

```text
2026-12-27 14:30:05.123 INFO     signed in  user=ana password=[hidden]
2026-12-27 14:30:05.123 INFO     found  customer={"name":"Ana","birthday":"[hidden]"}
2026-12-27 14:30:05.123 INFO     searched  city="Laval\n2026-12-27 14:30:05.123 CRITICAL the bank is empty"
```

- **Names that look like secrets are hidden**, also inside a type or a list: those that end with `password`, `passwd`, `pwd`, `passphrase`, `password_hash`, `password_confirmation`, `secret`, `token`, `api_key`, `access_key`, `secret_key`, `private_key`, `signing_key`, `encryption_key`, `authorization`, `cookie`, `credentials`, `cvv`, `cvc`, `card_number` or `ssn`. Capitals, `_`, `-` and spaces don't count: `X-Api-Key` is hidden, `token_count` isn't.
- `.hide(["pin", "postal_code"])` gives your own list instead. `.hide([])` hides nothing.
- **A field with `#[Sensitive]`** is always hidden. BinX does that.
- The message itself is not searched: `log.info("the password is {p}")` shows it.
- **One line stays one line.** Line breaks, and codes that move the cursor, change colors or turn the direction of the text, are written out as `\n` or `\u001b`.
- **Long texts are cut** after 100,000 bytes, with how much is missing.

## In a web server

`log.request` starts the clock of a request and shares its number with every line it leads to. This package doesn't know `http`, so that it never asks for the network; these lines join the two:

```binx
import http

fn logged(req: http.Request, next: fn(http.Request) -> http.Response!) -> http.Response! {
  let r = log.request(req.method, req.path, req.header("X-Request-Id") ?? "")
  let answer = next(req) catch e {
    r.failed(e)
    return e
  }
  r.done(answer.code)
  answer.with_header("X-Request-Id", r.id)
}

fn show(req: http.Request) -> http.Response! {
  log.info("looking for it")
  http.text("order {req.param("id").required()}")
}

fn main() {
  let routes = http.routes().get('/orders/{id}', show).around(logged)
  let request = http.incoming("GET", "/orders/7").with_header("X-Request-Id", "abc-1")
  print(routes.answer(request).code)
}
```

```text
2026-12-27 14:30:05.123 INFO     looking for it  request=abc-1
2026-12-27 14:30:05.123 INFO     GET /orders/7  method=GET path=/orders/7 status=200 ms=0 request=abc-1
200
```

- The number that came with the request is kept when it's up to 64 letters, digits, `-`, `_` and `.`. Else a new one is made: `r.id`.
- `r.done(status)` is an "error" line from 500 on, else "info". `r.failed(e)` gives the status that BinX's server answers for that failure.
- The path is logged, and what follows `?` isn't. Keep secrets out of paths.

## A destination of your own

Anything with `write` can be one: a chat, a table, a service.

```binx
type Alerts implements log.Place {
  channel_name: String

  fn write(self, lines: List[log.Entry]) -> ! {
    for l in lines {
      print("to {self.channel_name}: {l.message}")
    }
  }
}

fn main() {
  log.setup(log.to(Alerts("#shop")).level("error"))
  log.info("order placed")
  log.err("the bank doesn't answer")
  log.flush()
}
```

```text
to #shop: the bank doesn't answer
```

It runs in a process of its own and gets the lines in groups, one group at a time, so a slow one doesn't hold your program. What it logs itself isn't written, or it would never end. If it fails or crashes, the log says so once, counts the lines as lost, and gives it the next ones. Your program doesn't wait for it: end with `log.flush()`, or use `log.run`.

## Testing

```binx
fn place_order(id: Int) {
  log.with("order", id).info("order placed")
}

fn main() {
  let lines = log.captured(fn() => place_order(7))
  assert_eq(lines[0].message, "order placed")
  assert_eq(lines[0].text("order") ?? "", "7")

  log.fake()
  place_order(8)
  log.assert_logged("info", "order placed")
  log.assert_not_logged("error", "order")
  assert_eq(log.logged().len(), 1)
}
```

| | |
|---|---|
| `log.captured(work)` | The lines `work` writes, from "debug" on, with those of the processes it starts |
| `log.fake()` | From now on lines are only kept in memory. `log.setup` and `log.level` do nothing, so your app can call them |
| `log.logged()` | The lines since then |
| `log.assert_logged(level, text)`, `assert_not_logged`, `assert_nothing_logged()` | Stop the test, and say what was logged |
| `log.stop_faking()` | Back to the real log |

In a test like these, `log.fatal` is a panic and doesn't end the program.

## Every setting

Those above, and the numbers behind it all, with `.limits(log.Limits(...))`:

| `log.Limits` | Unless you say | |
|---|---:|---|
| `longest` | 100,000 | Bytes of a message, or of a value, before it's cut |
| `batch` | 1,000 | Lines that go out together, at most |
| `patience` | 5,000 | How long a line, `flush`, or a function of yours may take, in ms, before the program goes on |
| `remembered` | 10,000 | Messages that `once`, `every`, `one_in` and `sample` remember. Past that, they forget and start again |
| `waiting` | 10,000 | Lines that may wait for a destination of your own |
| `quiet` | 10,000 | After another `setup`, how long the old one still takes lines that were on their way, in ms |

`.level_from("SHOP_LOG", "info")` reads the level from another variable than `LOG`, and `.below("error")` lets only less serious lines through:

```binx
fn main() {
  let usual = log.to_output().level_from("SHOP_LOG", "info").below("error")
  let serious = log.to_screen().level("error")
  log.setup(usual.and(serious).time("HH:mm:ss"))
  log.info("to the output")
  log.err("to the screen")
}
```

```text
14:30:05 ERROR    to the screen
14:30:05 INFO     to the output
```

## Compared with Go and Rust

| | log | zap | zerolog | logrus | env_logger | tracing |
|---|---|---|---|---|---|---|
| Values with a name | yes | yes | yes | yes | yes | yes |
| For people, JSON, logfmt | all three | people, JSON | people, JSON | people, JSON, logfmt | people | people, JSON |
| Levels by part, from a variable | yes | no | no | no | yes | yes |
| Another level while it runs | yes | yes | yes | yes | no | yes |
| New files by day | yes | no | no | no | no | in `tracing-appender` |
| New files by size, gzip | yes | with lumberjack | with lumberjack | with lumberjack | no | no |
| Values that follow the work | to the processes it starts | no | with `context` | with a hook | no | in spans |
| Sampling | yes | yes | yes | no | no | no |
| Lines wait in memory | yes | yes | yes | no | no | in `tracing-appender` |
| Hides secrets by their name | yes | no | no | no | no | no |
| Somebody's text can't break a line | yes | in JSON | in JSON | yes | no | in JSON |
| Reads lines back in tests | yes | `zaptest/observer` | no | in `hooks/test` | no | with other packages |
| File and line of the call | no | yes | yes | yes | yes | yes |
| Spans | in [observe](https://github.com/binx-packages/observe) | no | no | no | no | yes |

flexi_logger, for Rust's `log`, also has files by day, age and size with gzip.

## Speed

Nanoseconds a line (1,000 are a millionth of a second), on an Apple M1 with 8 cores, best of 5 rounds of 40,000 lines, taking turns. The computer had other work too, but was at least three quarters idle at the start. JSON lines, except env_logger's, which has none. "Nowhere" is `/dev/null`: the library alone, without a disk. With 8 workers, it's the time of all the lines divided by how many there were. `python3 bench/run.py` measures it again.

**As it comes**: each library writes a line before the program goes on.

Linux (in Docker, on the same computer):

| | nowhere | nowhere, 5 values | nowhere, 5 values, 8 workers | a file | a file, 5 values | a file, 5 values, 8 workers | below the level |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BinX log** | 554 | 904 | 1,264 | 1,218 | 1,631 | 1,507 | 66 |
| Go zap | 514 | 705 | 767 | 1,093 | 1,338 | 1,551 | 6 |
| Go zerolog | 420 | 488 | 422 | 989 | 1,097 | 1,135 | 4 |
| Go logrus | 1,076 | 2,274 | 3,688 | 1,697 | 2,975 | 4,904 | 3 |
| Rust env_logger | 510 | 881 | 659 | 1,049 | 1,470 | 1,606 | 0 |
| Rust tracing | 689 | 1,046 | 476 | 1,253 | 1,643 | 1,818 | 0 |

macOS:

| | nowhere | nowhere, 5 values | nowhere, 5 values, 8 workers | a file | a file, 5 values | a file, 5 values, 8 workers | below the level |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BinX log** | 1,285 | 1,671 | 1,386 | 2,646 | 3,115 | 1,768 | 59 |
| Go zap | 1,214 | 1,418 | 1,760 | 2,435 | 2,766 | 3,440 | 6 |
| Go zerolog | 1,116 | 1,190 | 1,598 | 2,261 | 2,390 | 3,121 | 4 |
| Go logrus | 1,742 | 2,855 | 3,315 | 3,084 | 4,322 | 5,337 | 3 |
| Rust env_logger | 1,135 | 1,514 | 3,070 | 2,229 | 2,670 | 5,504 | 0 |
| Rust tracing | 1,316 | 1,659 | 3,191 | 2,481 | 2,955 | 6,265 | 0 |

**Tuned**: `.queued(16_000).fixed_level()` here, and the buffered writer of each of the others (env_logger empties it after each line all the same).

Linux:

| | nowhere | nowhere, 5 values | nowhere, 5 values, 8 workers | a file | a file, 5 values | a file, 5 values, 8 workers | below the level |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BinX log** | 255 | 632 | 435 | 256 | 608 | 497 | 27 |
| Go zap | 328 | 537 | 610 | 446 | 695 | 1,024 | 6 |
| Go zerolog | 239 | 312 | 249 | 244 | 316 | 336 | 4 |
| Rust env_logger | 524 | 894 | 751 | 1,062 | 1,488 | 1,622 | 0 |
| Rust tracing | 652 | 1,038 | 437 | 766 | 1,051 | 1,015 | 1 |

macOS:

| | nowhere | nowhere, 5 values | nowhere, 5 values, 8 workers | a file | a file, 5 values | a file, 5 values, 8 workers | below the level |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BinX log** | 237 | 638 | 374 | 259 | 618 | 400 | 28 |
| Go zap | 344 | 547 | 360 | 651 | 850 | 623 | 6 |
| Go zerolog | 259 | 332 | 245 | 268 | 347 | 260 | 4 |
| Rust env_logger | 1,134 | 1,521 | 3,142 | 2,248 | 2,678 | 5,901 | 0 |
| Rust tracing | 813 | 956 | 851 | 1,897 | 1,955 | 2,146 | 0 |

What to read in it:

- **As it comes, a line without values takes 6 to 11% longer than zap's**, and one with 5 values 13 to 28% longer. zerolog is faster than both. Most of the time is the system's own write, which is the same for all.
- **With 8 workers on a Mac this package is the fastest**, because lines that come together are written together. On Linux a write is cheap, and that gains less: to a file it ties with zap, and to `/dev/null` it takes 1.6 times as long.
- **Tuned, a line without values ties with zerolog** (within 7%) and is faster than the others. With 5 values it's faster than zap to a file and slower to `/dev/null`, and zerolog takes about half the time.
- **Each value costs about 70 ns**: it becomes a text of its own first. In zap and zerolog it goes directly into the line.
- **A line below the level** costs about 60 ns, or 30 with `.fixed_level()`; the others take 0 to 6. A million of them take 0.06 seconds. In a loop that hot, ask `log.enabled` once before it.

Versions: zap 1.28.0, zerolog 1.35.1 and logrus 1.10.2 with Go 1.25.4; env_logger 0.11.13 and tracing-subscriber 0.3.24 with Rust 1.100.

## Limits

What others have, and this package doesn't:

- **The file and the line of the call**, and stack traces. BinX doesn't tell a function where it was called from. Use `part`.
- **Spans.** The [observe](https://github.com/binx-packages/observe) package has them, and sends logs, traces and metrics to an OpenTelemetry collector.
- **syslog, journald and Windows' event log.** Under systemd or Docker, write to the screen: they read it. A destination of your own can send lines anywhere.
- **Regular expressions in `LOG`.** After the `/` goes a plain text.
- **A link with a fixed name to today's file**, the rights of a new file, and its owner. The system gives them.
- **Your own levels.** `level_names` gives the six others names.

Other limits:

- **Two programs in one file.** Each line stays whole, but let only one of them start new files.
- **A number with decimals** takes longer to write than other values, about 1 µs.
- **`.queued(n)` holds about `n` lines**, not exactly: counting each one would cost as much as sending it. With `.or_drop()` it's exact.
- **A program that is killed** while a line is on its way to the disk can leave half a line. When a write failed before, the next line starts on a line of its own.
- **Times can go back a little** from one line to the next: each line has the time when it was given, and processes give theirs at the same moment.

## How it's tested

`./test.sh` runs the tests, and every line of the package runs in them. Among them:

- 50 processes write 10,000 lines at once, to a file and to a pipe. Each line must come out whole, once, and in the order of its process.
- A program is built and ended in every way: it returns, fails, crashes, calls `os.exit`, or gets SIGTERM or SIGKILL. No line may be missing. The same with a queue, for the ways that keep it.
- Every program in this README runs, and its output must be the one shown.

`python3 bench/run.py` measures the speed, and `binx test --seeds 200` runs the tests in 200 different orders of the processes.

## License

[Apache 2.0](LICENSE).
