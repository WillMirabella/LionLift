import { useEffect, useState } from "react";
import { router, Tabs } from "expo-router";
import { FlatList, ScrollView } from "react-native";
import UserViewSelector from "../../components/user-view-selector";
import UserCard from "../../components/user-card";
import { screenStyles as styles } from '../../constants/screen-styles';
import { User } from "../../models/user";

const API_URL = process.env.EXPO_PUBLIC_API_URL;

export default function BrowseScreen() {
  const [expanded, setExpanded] = useState(false);
  
  // Trys to v{erify a verification code
  const handleGetUsers = async () => {
    try {
      const response = await fetch(`${API_URL}/api/users`, {
        method: 'GET',
        headers: {'Content-Type': 'application/json',},
      });

      const result = await response.json();
      if (result['error']!=null){
        console.log(result['error']);
      } else {
        console.log(result);
        let usersMap = result.map((user: any) => new User(
          user["first_name"],
          user["last_name"],
          user["phone"],
          user["email"],
          user["gender"],
          user["description"],
          user["gradYear"],
          user["major"],
          [user["scheduleStart"], user["scheduleEnd"]],
          user["address"],
          user["preferredPayment"],
          user["carId"]
        ));
        console.log(usersMap);
        return usersMap;
      }
    } catch (error) {
      console.error('Error submitting data:', error);
    }
  };
  const [users, setUsers] = useState([]);

  useEffect(() => {
    handleGetUsers().then((result) => {
      setUsers(result);
    });
  }, []);

  return (
    <>
      <Tabs.Screen options={{
        headerRight: () => <UserViewSelector expanded={expanded} onChange={setExpanded} />,
      }} />
        <FlatList
          style={styles.screen}
          contentContainerStyle={styles.content}
          data={users}
          renderItem={({ item }) => <UserCard user={item} expanded={expanded} />}
          keyExtractor={(item : User) => item.email}
        />
    </>
  );
}
