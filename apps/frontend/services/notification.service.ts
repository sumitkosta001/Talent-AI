import { DEV_MODE, NOTIFICATIONS_BACKEND_READY } from '@/lib/config';
import { mockDelay } from '@/lib/mockDelay';
import { Notification, NotificationStats } from '@/types/notification';
import { MOCK_NOTIFICATIONS } from '@/mock/notifications';
import { calculateNotificationStats } from '@/mock/notificationStats';
import { apiClient } from '@/lib/apiClient';

export class NotificationService {
  static getLocalNotifications(): Notification[] {
    if (typeof window === 'undefined') return MOCK_NOTIFICATIONS;
    const stored = localStorage.getItem('talentai_notifications');
    if (!stored) {
      localStorage.setItem('talentai_notifications', JSON.stringify(MOCK_NOTIFICATIONS));
      return MOCK_NOTIFICATIONS;
    }
    return JSON.parse(stored);
  }

  static saveLocalNotifications(notifs: Notification[]) {
    if (typeof window === 'undefined') return;
    localStorage.setItem('talentai_notifications', JSON.stringify(notifs));
  }

  static async getNotifications(): Promise<Notification[]> {
    if (DEV_MODE || !NOTIFICATIONS_BACKEND_READY) {
      await mockDelay(200);
      return this.getLocalNotifications();
    }

    try {
      const res = await apiClient.get('/api/v1/notifications?limit=100');
      if (res.ok) {
        const data = await res.json();
        return Array.isArray(data) ? data : [];
      }
    } catch {
      // fallback on error
    }
    return this.getLocalNotifications();
  }

  static async getNotificationById(id: string): Promise<Notification | null> {
    const notifs = await this.getNotifications();
    return notifs.find((n) => n.id === id) || null;
  }

  static async toggleRead(id: string, read: boolean): Promise<Notification> {
    if (DEV_MODE || !NOTIFICATIONS_BACKEND_READY) {
      await mockDelay(100);
      const notifs = this.getLocalNotifications();
      const idx = notifs.findIndex((n) => n.id === id);
      if (idx === -1) throw new Error('Notification not found');
      notifs[idx].read = read;
      this.saveLocalNotifications(notifs);
      return notifs[idx];
    }

    try {
      const res = await apiClient.patch(`/api/v1/notifications/${id}/read`, { read });
      if (res.ok) {
        return await res.json();
      }
    } catch {
      // fallback
    }

    // fallback update
    const notifs = this.getLocalNotifications();
    const idx = notifs.findIndex((n) => n.id === id);
    if (idx !== -1) {
      notifs[idx].read = read;
      this.saveLocalNotifications(notifs);
      return notifs[idx];
    }
    return {
      id,
      type: 'Application Status Updates',
      category: 'Applications',
      priority: 'Medium',
      title: 'Notification',
      description: '',
      timestamp: new Date().toISOString(),
      read,
    };
  }

  static async markAllRead(): Promise<Notification[]> {
    if (DEV_MODE || !NOTIFICATIONS_BACKEND_READY) {
      await mockDelay(300);
      const notifs = this.getLocalNotifications();
      const updated = notifs.map((n) => ({ ...n, read: true }));
      this.saveLocalNotifications(updated);
      return updated;
    }

    try {
      const res = await apiClient.patch('/api/v1/notifications/read-all', {});
      if (res.ok) {
        const data = await res.json();
        return Array.isArray(data) ? data : [];
      }
    } catch {
      // fallback
    }

    const notifs = this.getLocalNotifications();
    const updated = notifs.map((n) => ({ ...n, read: true }));
    this.saveLocalNotifications(updated);
    return updated;
  }

  static async deleteNotification(id: string): Promise<boolean> {
    if (DEV_MODE || !NOTIFICATIONS_BACKEND_READY) {
      await mockDelay(200);
      const notifs = this.getLocalNotifications();
      const filtered = notifs.filter((n) => n.id !== id);
      this.saveLocalNotifications(filtered);
      return true;
    }

    try {
      const res = await apiClient.delete(`/api/v1/notifications/${id}`);
      if (res.ok) {
        return true;
      }
    } catch {
      // fallback
    }

    const notifs = this.getLocalNotifications();
    const filtered = notifs.filter((n) => n.id !== id);
    this.saveLocalNotifications(filtered);
    return true;
  }

  static async clearAll(): Promise<boolean> {
    if (DEV_MODE || !NOTIFICATIONS_BACKEND_READY) {
      await mockDelay(200);
      this.saveLocalNotifications([]);
      return true;
    }

    try {
      const res = await apiClient.delete('/api/v1/notifications');
      if (res.ok) {
        return true;
      }
    } catch {
      // fallback
    }

    this.saveLocalNotifications([]);
    return true;
  }

  static async getStats(): Promise<NotificationStats> {
    if (DEV_MODE || !NOTIFICATIONS_BACKEND_READY) {
      await mockDelay(200);
      const notifs = this.getLocalNotifications();
      return calculateNotificationStats(notifs);
    }

    try {
      const res = await apiClient.get('/api/v1/notifications/stats');
      if (res.ok) {
        return await res.json();
      }
    } catch {
      // fallback
    }

    const notifs = this.getLocalNotifications();
    return calculateNotificationStats(notifs);
  }
}
