// Isolated browser container. Forward localhost to this Compose project's API only.
import net from "node:net";
import tls from "node:tls";
import { readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { once } from "node:events";

const engine = process.argv[2];
if (!["chromium", "firefox", "webkit"].includes(engine))
  throw Error("Choose a Playwright browser");
let token = "";
for await (const input of process.stdin) token += input;
if (!token.trim()) throw Error("Empty test fixture code");
function connect(client) {
  const upstream = net.connect(8000, "api");
  upstream.on("error", () => client.destroy());
  client.on("error", () => upstream.destroy());
  client.pipe(upstream).pipe(client);
}
const server =
  engine === "webkit"
    ? tls.createServer(
        {
          key: readFileSync("/tmp/localhost.key"),
          cert: readFileSync("/tmp/localhost.crt"),
        },
        connect,
      )
    : net.createServer(connect);
server.listen(8080, "localhost");
await once(server, "listening");
const command = spawn(
  "node",
  [
    "node_modules/@playwright/test/cli.js",
    "test",
    "--project=" + engine,
    "--reporter=line",
  ],
  {
    env: { ...process.env, SUPPORT_TEST_TOKEN: token.trim() },
    stdio: ["ignore", "inherit", "inherit"],
  },
);
const [code] = await once(command, "exit");
server.close();
process.exitCode = code ?? 1;
