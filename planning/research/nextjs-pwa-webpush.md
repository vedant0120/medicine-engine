# Next.js PWA + Web Push Notifications

## PWA Approach (Next.js 14/15)
Use the **official Next.js zero-dependency approach** — no plugin needed.
- `next-pwa` (shadowwalker) is stale (last release Dec 2022, Pages Router only)
- **Serwist** (`@serwist/next`) is recommended if advanced offline caching is needed
- For push notifications, custom `public/sw.js` is sufficient

## Service Worker Setup
```js
// public/sw.js — served statically at /sw.js
// Register from a 'use client' component:
const registration = await navigator.serviceWorker.register('/sw.js', {
  scope: '/',
  updateViaCache: 'none',
});
```

Manifest: create `app/manifest.ts` using Next.js built-in `MetadataRoute.Manifest`.

## VAPID Key Generation
```bash
npx web-push generate-vapid-keys
```
Store in `.env`:
```
NEXT_PUBLIC_VAPID_PUBLIC_KEY=<base64url public key>
VAPID_PRIVATE_KEY=<base64url private key>
```

## Browser Push Subscription Flow
```js
// In a 'use client' component
const registration = await navigator.serviceWorker.ready;
const subscription = await registration.pushManager.subscribe({
  userVisibleOnly: true,
  applicationServerKey: urlBase64ToUint8Array(process.env.NEXT_PUBLIC_VAPID_PUBLIC_KEY),
});
// Send to backend
await fetch('/api/push/subscribe', {
  method: 'POST',
  body: JSON.stringify(subscription.toJSON()),
  headers: { 'Content-Type': 'application/json' },
});

// Helper
function urlBase64ToUint8Array(base64String) {
  const padding = '='.repeat((4 - base64String.length % 4) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  return Uint8Array.from(atob(base64), c => c.charCodeAt(0));
}
```

## Send Push from Python Backend
```bash
pip install pywebpush
```
```python
from pywebpush import webpush

webpush(
    subscription_info={
        "endpoint": subscription.endpoint,
        "keys": {"p256dh": subscription.p256dh, "auth": subscription.auth}
    },
    data=json.dumps({"title": "Price Drop!", "body": "Metformin is now ₹12", "url": "/drug/metformin"}),
    vapid_private_key=settings.VAPID_PRIVATE_KEY,
    vapid_claims={"sub": "mailto:admin@medcompare.in"}
)
```

## Service Worker — Handle Push + Click
```js
// public/sw.js
self.addEventListener('push', event => {
  const data = event.data.json();
  event.waitUntil(
    self.registration.showNotification(data.title, {
      body: data.body,
      icon: '/icon-192x192.png',
      data: { url: data.url || '/' },
    })
  );
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  const url = event.notification.data.url;
  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then(windowClients => {
      for (const client of windowClients) {
        if (client.url.includes(url) && 'focus' in client) return client.focus();
      }
      return clients.openWindow(url);
    })
  );
});
```

## Sources
- https://nextjs.org/docs/app/guides/progressive-web-apps
- https://github.com/web-push-libs/pywebpush
- https://developer.mozilla.org/en-US/docs/Web/API/Push_API
- https://github.com/serwist/serwist
