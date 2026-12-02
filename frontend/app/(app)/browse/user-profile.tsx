import ProfileScreen  from "../../../components/profile";
import { useLocalSearchParams } from "expo-router";

export default function UserProfileScreen() {
  const { user } = useLocalSearchParams<{ user: string }>();
  return (
    <ProfileScreen 
      user={JSON.parse(user)}
    />
  )
}