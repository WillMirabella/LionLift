import { useEffect, useState } from "react";
import ProfileScreen from "../../components/profile";
import {ActivityIndicator, View} from 'react-native';
const API_URL = process.env.EXPO_PUBLIC_API_URL;

export default function PersonalProfileScreen() {
  const [isLoading, setLoading] = useState(true);

  const handleGetSelf = async () => {
    try {
      const response = await fetch(`${API_URL}/api/users/me`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json', },
      });

      const result = await response.json();

      if (result['error'] != null) {
        console.log(result['error']);
      } else {
        return result;
      }
    } catch (error) {
      console.error('Error submitting data:', error);
    } finally {
      setLoading(false);
    }
  };

  const [user, setUser] = useState("");

  useEffect(() => {
    handleGetSelf().then((result) => {
      setUser(result);
      console.log(user);
    });
  }, []);

  return (
    <>
      {isLoading ? (
          <ActivityIndicator />
        ) : (
          <ProfileScreen
            user={user}
          />
      )}
      </>
  )
}
