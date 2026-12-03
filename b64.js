// Base64 helpers for the 3D viewer (browser + node-testable).
// b64ToArrayBuffer: chunked base64 -> ArrayBuffer (avoids atob stack limits).
// arrayBufferToBase64: chunked ArrayBuffer -> base64 (for sending files to Python).
function b64ToArrayBuffer(b64) {
  const bin = atob(b64);
  const len = bin.length;
  const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}

function arrayBufferToBase64(buf) {
  const bytes = new Uint8Array(buf);
  let bin = "";
  const CHUNK = 0x8000;
  for (let i = 0; i < bytes.length; i += CHUNK) {
    bin += String.fromCharCode.apply(null, bytes.subarray(i, i + CHUNK));
  }
  return btoa(bin);
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { b64ToArrayBuffer, arrayBufferToBase64 };
}
