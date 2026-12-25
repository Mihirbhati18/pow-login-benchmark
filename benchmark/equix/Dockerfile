# Builds equix.wasm without installing Rust on this computer.
FROM rust:1.92-slim AS build
RUN rustup target add wasm32-unknown-unknown
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src src
RUN cargo build --locked --release --target wasm32-unknown-unknown

FROM scratch
COPY --from=build /src/target/wasm32-unknown-unknown/release/equix_wasm.wasm /equix.wasm
