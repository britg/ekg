# ekg

**Does your project have life?** A self-hosted observability stack for creators. Follow the request, the release, the post, and the people who showed up. Written in [Blood](https://blood-lang.org/) and licensed under [MIT](LICENSE).

Early development. Ingest OpenTelemetry and creator events into a local SQLite file. Queue posts for multiple profiles and inspect each delivery separately.

## Build

Install [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) and Clang 16 or newer. The binary links to the host libcurl for outbound HTTPS. Ubuntu builds need `libcurl4-openssl-dev`.

```sh
git clone https://github.com/britg/ekg
cd ekg
make test
make build
export EKG_TOKEN="$(./ekg keygen)"
export EKG_INGEST_TOKEN="$(./ekg keygen)"
./ekg serve
```

Open [127.0.0.1:7331](http://127.0.0.1:7331/) and sign in with the owner key. Save both keys in your private environment before restarting. Use a private directory for the database.

## Send a signal

```sh
curl -sS http://127.0.0.1:7331/api/events \
  -H "Authorization: Bearer $EKG_INGEST_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"kind":"event","name":"signup","source":"web","campaign":"launch"}'
```

Existing OpenTelemetry SDKs can use OTLP/HTTP with JSON or Protobuf, including gzip.

```sh
export OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:7331
export OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
export OTEL_EXPORTER_OTLP_HEADERS="Authorization=Bearer%20$EKG_INGEST_TOKEN"
```

The default listener is loopback. Use an HTTPS reverse proxy for remote access. Blood is pre-alpha. Test against a copy before trusting the only copy of your data to this project.
