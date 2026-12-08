import { useCallback, useEffect, useState } from "react";
import ProfileScreen from "../../components/profile";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { getToken } from "../../services/user-service";
import { NETWORK_ERROR, readJson } from "../../services/api-errors";
import { colors } from "../../constants/colors";

const API_URL = process.env.EXPO_PUBLIC_API_URL;

export default function PersonalProfileScreen() {
  const [isLoading, setLoading] = useState(true);
  const [user, setUser] = useState<Record<string, any> | undefined>(undefined);
  const [error, setError] = useState("");

  const handleGetSelf = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const token = await getToken();
      const response = await fetch(`${API_URL}/api/users/me`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
      });

      const result = await readJson(response);

      if (result['error'] != null) {
        console.log(result['error']);
        setError(result['error']);
      } else {
        setUser(result);
      }
    } catch (error) {
      console.error('Error submitting data:', error);
      setError(NETWORK_ERROR);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    handleGetSelf();
  }, [handleGetSelf]);

  if (isLoading) return <ActivityIndicator />;

  // Without the saved profile the screen used to open empty and editable, and
  // saving it would have replaced the real profile with blanks
  if (!user) {
    return (
      <View style={styles.messageBox}>
        <Text accessibilityRole="alert">{error || NETWORK_ERROR}</Text>
        <Pressable accessibilityRole="button" onPress={handleGetSelf} style={styles.retry}>
          <Text>Try again</Text>
        </Pressable>
      </View>
    );
  }

  return (
    <ProfileScreen
      user={user}
      isPersonal={true}
    />
  );
}

const styles = StyleSheet.create({
  messageBox: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 12, padding: 24 },
  retry: { minHeight: 44, padding: 12, borderRadius: 6, backgroundColor: `${colors.accent}33` },
});
