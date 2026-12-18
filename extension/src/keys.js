// Session-only key storage.
//
// This is deliberately NOT the final design. Requirement A2 says keys belong in
// the OS keyring via a native-messaging host; that host does not exist yet.
// Until it does, keys live in `storage.session`, which Firefox clears when the
// browser exits, and are never written to prefs or `storage.local`.
//
// When the keyring host lands, this module is the only thing that changes.

const PREFIX = "key:";

export async function setKey(providerId, key) {
  // Write only our own key: earlier versions rewrote the whole store, which
  // could drop a concurrent write for another provider.
  await browser.storage.session.set({ [PREFIX + providerId]: key });
}

export async function getKey(providerId) {
  const store = await browser.storage.session.get(PREFIX + providerId);
  return store[PREFIX + providerId] || "";
}

export async function hasKey(providerId) {
  return Boolean(await getKey(providerId));
}

export async function clearKey(providerId) {
  await browser.storage.session.remove(PREFIX + providerId);
}
