import {
  StyleSheet,
} from "react-native";
import ProfileScreen  from "../../../components/profile";
import { useLocalSearchParams } from "expo-router";

export default function UserProfileScreen() {
  const { user } = useLocalSearchParams<{ user: string }>();
  console.log(user);
  return (
    <ProfileScreen 
      user={JSON.parse(user)}
    />
  )
}