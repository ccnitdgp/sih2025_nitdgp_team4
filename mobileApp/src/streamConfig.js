import { StreamVideoClient } from '@stream-io/video-react-native-sdk';

// Your Stream API key (safe to use in the client)
const API_KEY = 'djh59qqxckt3';

// Backend URL configuration
// - For Android emulator: use 10.0.2.2
// - For real device on same WiFi: use your computer's local IP (e.g., 192.168.x.x)
const BACKEND_URL = 'http://172.16.88.106:8000';

// IMPORTANT:
//  - Do NOT put your Stream secret in this file or anywhere in the app.
//  - For production you must create a small backend that signs user tokens with your secret.

/**
 * Create a token provider for a specific user
 */
const createTokenProvider = (userId) => async () => {
  console.log('[Stream] Fetching token for user:', userId);

  try {
    const response = await fetch(
      `${BACKEND_URL}/stream/video/token?user_id=${encodeURIComponent(userId)}`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      },
    );

    if (!response.ok) {
      const errorText = await response.text();
      console.error('[Stream] Token fetch failed:', errorText);
      throw new Error(`Failed to fetch Stream token: ${response.status}`);
    }

    const data = await response.json();
    if (!data.token) {
      throw new Error('Stream token missing in backend response');
    }

    console.log('[Stream] Token fetched successfully');
    return data.token;
  } catch (error) {
    console.error('[Stream] Token provider error:', error);
    throw error;
  }
};

/**
 * Initialize a Stream Video client for a specific user
 * @param {string} userId - The user ID (e.g., Patient UMID)
 * @param {string} [userName] - Optional display name for the user
 * @returns {StreamVideoClient} The initialized Stream Video client
 */
export const initializeStreamClient = (userId, userName) => {
  const user = {
    id: userId,
    name: userName || `User ${userId}`,
    image: `https://getstream.io/random_png/?id=${userId}&name=${userId}`,
  };

  const tokenProvider = createTokenProvider(userId);

  const client = new StreamVideoClient({
    apiKey: API_KEY,
    user,
    tokenProvider,
  });

  console.log('[Stream] StreamVideoClient created for user:', userId);

  return client;
};

/**
 * Disconnect and cleanup a Stream Video client
 * @param {StreamVideoClient} client - The client to disconnect
 */
export const disconnectStreamClient = async (client) => {
  if (client) {
    try {
      await client.disconnectUser();
      console.log('[Stream] Client disconnected');
    } catch (error) {
      console.error('[Stream] Error disconnecting client:', error);
    }
  }
};

export { API_KEY, BACKEND_URL };
