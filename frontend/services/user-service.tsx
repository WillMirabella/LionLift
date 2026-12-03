import * as SecureStore from 'expo-secure-store';
import { User } from "../models/user";

const API_URL = process.env.EXPO_PUBLIC_API_URL;

// Gets user's login token
export const getToken = async (): Promise<string | null> => {
  try {
    return await SecureStore.getItemAsync('token');
  } catch (error) {
    console.error('Error retrieving token:', error);
    return null;
  }
};

// Gets current user
export const getSelf = async (): Promise<User | null> => {
  try {
    const token = await getToken();
    const response = await fetch(`${API_URL}/api/users/me`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
    });

    const result = await response.json();
    if (!response.ok || result.error) {
      console.log(result.error);
      return null;
    }
    return result;
  } catch (error) {
    console.error('Error fetching current user:', error);
    return null;
  }
};

// Gets current user's car
export const getCar = async () => {
  try {
    const token = await getToken();
    const response = await fetch(`${API_URL}/api/users/car`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
    });

    const result = await response.json();
    if (!response.ok || result?.error) {
      return null;
    }
    return result;
  } catch (error) {
    console.error("Error fetching car:", error);
    return null;
  }
};

// Gets all users
export const getUsers = async (): Promise<User[]> => {
  try {
    const response = await fetch(`${API_URL}/api/users`, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });

    const result = await response.json();
    if (!response.ok || result.error) {
      console.log(result.error);
      return [];
    }
    return result;
  } catch (error) {
    console.error('Error fetching users:', error);
    return [];
  }
};

// Returns Miles away between two pairs of latitudes and longitudes
export const getMilesAway = async (
  lat1: number | null,
  lon1: number | null,
  lat2: number | null,
  lon2: number | null,
  signal?: AbortSignal
): Promise<number | null> => {
  if ([lat1, lon1, lat2, lon2].some(value => value == null || !Number.isFinite(value))) return null;

  try {
    const response = await fetch(`${API_URL}/api/users/miles-away`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lat1, lon1, lat2, lon2 }),
      signal,
    });

    const result = await response.json();
    if (!response.ok || result.error) {
      console.log(result.error);
      return null;
    }
    return typeof result.miles === "number" && Number.isFinite(result.miles) ? result.miles : null;
  } catch (error) {
    if (signal?.aborted) throw error;
    console.error('Error calculating distance:', error);
    return null;
  }
};

// Gets miles away from current user to all other users
export const getAllMilesAway = async (currentUser: User | null, userList: User[]): Promise<Record<number, number | null>> => {
  if (!currentUser?.latitude || !currentUser?.longitude) {
    console.log('Error: current user coordinates are missing');
    return {};
  }

  const entries = await Promise.all(
    userList.map(async (user) => {
      const miles = await getMilesAway(
        currentUser.latitude,
        currentUser.longitude,
        user.latitude,
        user.longitude
      );
      return [user.id, miles] as const;
    })
  );

  return Object.fromEntries(entries);
};
