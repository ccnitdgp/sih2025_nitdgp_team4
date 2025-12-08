/**
 * Location Service
 * Handles batching and sending location data to the backend
 */

const BACKEND_URL = 'http://172.16.88.106:8000';

// Configuration
const BATCH_SIZE = 10; // Send after 10 samples
const BATCH_INTERVAL_MS = 30000; // Or send every 30 seconds

export interface LocationSample {
  device_id: string;
  patient_umid?: number;
  doctor_id?: string;
  subject_type: 'patient' | 'doctor';
  timestamp: string;
  latitude: number;
  longitude: number;
  accuracy: number;
  altitude?: number;
  speed?: number;
  bearing?: number;
}

interface LocationBatchPayload {
  samples: LocationSample[];
}

class LocationService {
  private queue: LocationSample[] = [];
  private batchTimer: ReturnType<typeof setTimeout> | null = null;
  private isSending: boolean = false;

  /**
   * Add a location sample to the queue
   * Will automatically send when batch size or interval is reached
   */
  addSample(sample: LocationSample): void {
    this.queue.push(sample);
    console.log(
      `[LocationService] Added sample. Queue size: ${this.queue.length}`,
    );

    // Start timer if not already running
    if (!this.batchTimer) {
      this.startBatchTimer();
    }

    // Send immediately if batch size reached
    if (this.queue.length >= BATCH_SIZE) {
      this.sendBatch();
    }
  }

  /**
   * Start the batch timer
   */
  private startBatchTimer(): void {
    this.batchTimer = setTimeout(() => {
      this.sendBatch();
    }, BATCH_INTERVAL_MS);
  }

  /**
   * Clear the batch timer
   */
  private clearBatchTimer(): void {
    if (this.batchTimer) {
      clearTimeout(this.batchTimer);
      this.batchTimer = null;
    }
  }

  /**
   * Send the current batch to the backend
   */
  async sendBatch(): Promise<void> {
    // Clear timer
    this.clearBatchTimer();

    // Don't send if already sending or queue is empty
    if (this.isSending || this.queue.length === 0) {
      return;
    }

    this.isSending = true;

    // Take samples from queue
    const samplesToSend = [...this.queue];
    this.queue = [];

    const payload: LocationBatchPayload = {
      samples: samplesToSend,
    };

    try {
      console.log(
        `[LocationService] Sending ${samplesToSend.length} samples to backend`,
      );

      const response = await fetch(`${BACKEND_URL}/api/v1/locations`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Failed to send locations: ${response.status} - ${errorText}`);
      }

      const result = await response.json();
      console.log(
        `[LocationService] Successfully sent ${result.length} samples`,
      );
    } catch (error) {
      console.error('[LocationService] Error sending batch:', error);
      // Re-queue failed samples (prepend to keep order)
      this.queue = [...samplesToSend, ...this.queue];
      console.log(
        `[LocationService] Re-queued ${samplesToSend.length} samples. Queue size: ${this.queue.length}`,
      );
    } finally {
      this.isSending = false;

      // Restart timer if there are still items in the queue
      if (this.queue.length > 0 && !this.batchTimer) {
        this.startBatchTimer();
      }
    }
  }

  /**
   * Force send any remaining samples immediately
   * Call this before cleanup/unmount
   */
  async flush(): Promise<void> {
    await this.sendBatch();
  }

  /**
   * Clear all pending samples without sending
   */
  clear(): void {
    this.clearBatchTimer();
    this.queue = [];
    console.log('[LocationService] Queue cleared');
  }

  /**
   * Get current queue size
   */
  getQueueSize(): number {
    return this.queue.length;
  }
}

// Export singleton instance
export const locationService = new LocationService();

// Export class for testing
export { LocationService };

