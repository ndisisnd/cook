//! Prints the total of an order given on the command line.

use std::error::Error;
use std::io::{self, Write};

use clap::Parser;

#[derive(Debug, Parser)]
struct Cli {
    /// The order, as JSON.
    order: String,
}

fn main() -> Result<(), Box<dyn Error>> {
    let cli = Cli::parse();
    let total = orders::parse(&cli.order)?.total()?;
    writeln!(io::stdout(), "{total}")?;
    Ok(())
}
