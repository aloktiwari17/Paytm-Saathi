// Registered by Firebase Messaging at the origin root.
self.addEventListener('notificationclick', event => {
  event.stopImmediatePropagation();
  event.notification.close();
  event.waitUntil(self.clients.openWindow('/?saathiPush=history'));
});
importScripts('/saathi-firebase.js');
importScripts('https://www.gstatic.com/firebasejs/11.10.0/firebase-app-compat.js');
importScripts('https://www.gstatic.com/firebasejs/11.10.0/firebase-messaging-compat.js');
firebase.initializeApp(self.saathiConfig);
firebase.messaging();
