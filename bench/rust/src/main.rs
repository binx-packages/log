// The time of one line with log + env_logger and with tracing, for
// bench/run.py: bench <library> <case> <lines> <threads> <file, or - for the
// error output> <direct or buffered>
use std::fs::{File, OpenOptions};
use std::io::{BufWriter, Write};
use std::sync::Mutex;
use std::time::Instant;

fn plain_log(n: usize) {
    for _ in 0..n {
        log::info!("order placed");
    }
}
fn five_log(n: usize) {
    for i in 0..n {
        log::info!(order = i, city = "Laval", items = 3, paid = true, customer = "cust_81"; "order placed");
    }
}
fn below_log(n: usize) {
    for _ in 0..n {
        log::debug!("order placed");
    }
}
fn plain_tracing(n: usize) {
    for _ in 0..n {
        tracing::info!("order placed");
    }
}
fn five_tracing(n: usize) {
    for i in 0..n {
        tracing::info!(order = i, city = "Laval", items = 3, paid = true, customer = "cust_81", "order placed");
    }
}
fn below_tracing(n: usize) {
    for _ in 0..n {
        tracing::debug!("order placed");
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let (library, what) = (args[0].as_str(), args[1].as_str());
    let n: usize = args[2].parse().unwrap();
    let threads: usize = args[3].parse().unwrap();
    let path = if args[4] == "-" { "/dev/stderr" } else { &args[4] };
    let file: File = OpenOptions::new().create(true).append(true).open(path).unwrap();
    let buffered = args[5] == "buffered";
    let mut guard = None;
    if library == "env_logger" {
        let mut b = env_logger::Builder::new();
        b.filter_level(log::LevelFilter::Info).format_timestamp_millis();
        let to: Box<dyn Write + Send> =
            if buffered { Box::new(BufWriter::with_capacity(256 << 10, file)) } else { Box::new(file) };
        b.target(env_logger::Target::Pipe(to)).init();
    } else {
        let b = tracing_subscriber::fmt().json().with_max_level(tracing::Level::INFO);
        if buffered {
            let (to, g) = tracing_appender::non_blocking::NonBlockingBuilder::default().lossy(false).finish(file);
            guard = Some(g);
            b.with_writer(to).init();
        } else {
            b.with_writer(Mutex::new(file)).init();
        }
    }
    let run: fn(usize) = match (library, what) {
        ("env_logger", "plain") => plain_log,
        ("env_logger", "five") => five_log,
        ("env_logger", _) => below_log,
        (_, "plain") => plain_tracing,
        (_, "five") => five_tracing,
        _ => below_tracing,
    };
    let start = Instant::now();
    std::thread::scope(|s| {
        for _ in 0..threads {
            s.spawn(|| run(n / threads));
        }
    });
    drop(guard); // what the other thread still has is written
    log::logger().flush();
    println!("{}", start.elapsed().as_nanos() as f64 / n as f64);
}
