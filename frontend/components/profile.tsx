import {
  View,
  StyleSheet,
  Text,
  ScrollView,
  Keyboard,
} from "react-native";
import { colors } from "../constants/colors";
import { shadowStyles } from "../constants/shadow";
import Divider from "../components/divider";
import LabeledText from "../components/labeled-text";
import { SafeAreaView } from "react-native-safe-area-context";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { Carousel } from "react-native-reanimated-carousel";
import ComplexSchedule from "../components/schedule/complex-schedule";
import { useState, useEffect } from "react";
import RevealableLabeledText from "../components/revealable-text";
import { router } from "expo-router";
import Stepper from "../components/stepper";
import CustomTextInput from "../components/custom-text-input";
import IconButton from "../components/buttons/icon-button";
import * as SecureStore from 'expo-secure-store';
import Map from "../components/map";

function handleSignOut() {
  router.replace({
    pathname: '../sign-in',
  });
}

type Props = {
  user?: object;
  isPersonal?: boolean;
};

export default function ProfileScreen({ user, isPersonal = false }: Props) {
  // Track the current carousel page
  const [activeIndex, setActiveIndex] = useState(0);
  // reference: https://docs.expo.dev/router/reference/url-parameters/
  //const { firstName, lastName, gender, description, gradYear, major, preferredPayment } = useLocalSearchParams<{ firstName: string, lastName: string, gender: string, description: string, gradYear: string, major: string, preferredPayment: string }>();
  //const { user, isPersonal } = useLocalSearchParams<{ user: string, isPersonal: string }>();

  const { id, first_name, last_name, phone, email, gender, description, grad_year, major, schedule, preferred_payment, car, latitude, longitude } = user

  const API_URL = process.env.EXPO_PUBLIC_API_URL;

  // Track profile editing mode
  const [isEditing, setIsEditing] = useState(false);

  const mapUserToProfile = (u: any = {}) => ({
    name: [u.first_name, u.last_name].filter(Boolean).join(" "),
    description: u.description || "No description available.",
    gender: u.gender || "-",
    major: u.major || "-",
    gradYear: String(u.grad_year || "2030"),
    preferredPayment: u.preferred_payment || "-",
    phone: u.phone || "-",
    email: u.email || "-",
    street: u.street || "-",
    city: u.city || "-",
    state: u.state || "-",
    zipCode: u.zip_code || "-",
    make: u.car?.make || "-",
    model: u.car?.model || "-",
    year: String(u.car?.year || "2020"),
    color: u.car?.color || "-",
    schedule_hours: u.schedule_hours || "-",
  });

  // Profile information
  const [profile, setProfile] = useState(() => mapUserToProfile(user));

  // Temporary profile information while editing
  const [draftProfile, setDraftProfile] = useState(() => mapUserToProfile(user));

  // Keep state in sync if parent passes an updated `user` prop
  useEffect(() => {
    if (user && !isEditing) {
      const mapped = mapUserToProfile(user);
      setProfile(mapped);
      setDraftProfile(mapped);
    }
  }, [user]);

  // Enable editing
  const startEditing = () => {
    setDraftProfile({ ...profile });
    setIsEditing(true);
  };

  // Save profile changes
  const saveProfile = async () => {
    Keyboard.dismiss();

    const nameParts = (draftProfile.name || "").trim().split(/\s+/);
    const first_name = nameParts[0] || "";
    const last_name = nameParts.slice(1).join(" ");
    const cleanValue = (val: string) => (val === "-" || val.trim() === "" ? null : val.trim());

    console.log("Saving schedule:", {
      schedule_hours: draftProfile.schedule_hours,
    });

    try {
      const token = await getToken();
      const response = await fetch(`${API_URL}/api/users/update`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`,
        },
        body: JSON.stringify({
          first_name,
          last_name,
          description:
            draftProfile.description === "No description available."
              ? null
              : cleanValue(draftProfile.description),
          gender: cleanValue(draftProfile.gender),
          major: cleanValue(draftProfile.major),
          grad_year: cleanValue(draftProfile.gradYear),
          preferred_payment: cleanValue(draftProfile.preferredPayment),
          phone: cleanValue(draftProfile.phone),
          schedule: draftProfile.schedule_hours,
          schedule_hours: draftProfile.schedule_hours,
        }),
      });

      const updatedUser = await response.json();

      if (!response.ok) {
        console.error("Failed to update profile:", updatedUser);
        return;
      }

      const normalizedUser = mapUserToProfile(updatedUser);
      setProfile(normalizedUser);
      setDraftProfile(normalizedUser);
      setIsEditing(false);
    } catch (err) {
      console.error("Network error updating profile:", err);
    }
  };

  // Cancel profile changes
  const cancelEditing = () => {
    Keyboard.dismiss();
    setDraftProfile({ ...profile });
    setIsEditing(false);
  };

  // Update an individual profile field
  const updateField = (
    field: keyof typeof profile,
    value: string
  ) => {
    setDraftProfile((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  const getToken = async () => {
    try {
      return await SecureStore.getItemAsync("token");
    } catch (error) {
      console.error('Error retrieving token:', error);
      return null;
    }
  };

  const revealPrivateFields = async () => {
    const token = await getToken();
    const response = await fetch(`${API_URL}/api/contacts/${id}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    });
    const result = await response.json();
    setRevealedData(result);
  };
  const [revealedData, setRevealedData] = useState<{ email?: string; phone?: string }>({});

  // Display editable or regular profile fields
  const renderField = (
    label: string,
    field: keyof typeof profile
  ) => {
    if (isEditing) {
      return (
        <View style={styles.editableRow}>
          <Text style={{ fontSize: 18, fontWeight: "700", color: colors.primary, }}>
            {label}
          </Text>
          <View style={{ flex: 1 }}>
            <CustomTextInput
              label={""}
              value={draftProfile[field]}
              placeholder={`Enter ${label.toLowerCase()}`}
              onChangeText={(text) => updateField(field, text)}
              keyboardType={
                field === "phone" ? "phone-pad" :
                  field === "gradYear" ? "numeric" :
                    "default"
              }
              returnKeyType="done"
              onSubmitEditing={() => Keyboard.dismiss()}
            />
          </View>
        </View>
      );
    } else if (label == "Email" || label == "Phone Number") {
      return (
        <RevealableLabeledText
          label={label}
          value={revealedData[field] ?? profile[field]}
          onReveal={revealPrivateFields}
        />
      );
    } else {
      return (
        <LabeledText
          label={label}
          value={profile[field]}
        />
      );
    }

  };

  // Profile carousel cards
  const cards = [
    // Card 1: About
    <View style={styles.card}>
      <ScrollView
        style={{ flex: 1 }}
        contentContainerStyle={{ paddingBottom: 24 }}
        automaticallyAdjustKeyboardInsets={true}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="interactive"
        showsVerticalScrollIndicator={true}
        nestedScrollEnabled
      >
        {isEditing ? (
          <View>
            <Text style={styles.heading}>About</Text>

            {/* Editable description */}
            <CustomTextInput
              label={""}
              value={draftProfile.description}
              onChangeText={(text) => updateField("description", text)}
              multiline
              returnKeyType="return"
              placeholder="Enter your description"
              onSubmitEditing={() => Keyboard.dismiss()}
            />
          </View>
        ) : (
          <View>
            <View style={{ flex: 1 }}>
              <Text style={styles.heading}>About</Text>

              <Text style={styles.subheading}>
                {profile.description}
              </Text>
            </View>
          </View>
        )}

        <Divider />

        {renderField("Gender", "gender")}
        {renderField("Major", "major")}
        {renderField("Graduation Year", "gradYear")}
        {renderField("Preferred Payment", "preferredPayment")}

        <Divider />

        {renderField("Phone Number", "phone")}
        <RevealableLabeledText
          label={"Email"}
          value={email}
          onReveal={revealPrivateFields}
        />
      </ScrollView>
    </View>,

    // Card 1.25: Car Info (only for personal profile)
    <View style={styles.card}>
      <ScrollView
        style={{ flex: 1 }}
        contentContainerStyle={{ paddingBottom: 24 }}
        automaticallyAdjustKeyboardInsets={true}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="interactive"
        showsVerticalScrollIndicator={true}
        nestedScrollEnabled
      >
        <Text style={styles.heading}>Car Information</Text>
        
        {renderField("Make", "make")}
        {renderField("Model", "model")}
        {renderField("Year", "year")}
        {renderField("Color", "color")}
      </ScrollView>
    </View>,

    // Card 2: Schedule
    <View style={styles.card}>
      <View style={styles.map}>
        <ComplexSchedule isEditing={isEditing} value={draftProfile.schedule_hours} />
      </View>
    </View>,

    // Card 3: Map
    <View style={styles.card}>
      <Text style={styles.heading}>Map</Text>
      <View style={styles.map}>
        <Map
          isMini={true}
          startingLatitude={latitude}
          startingLongitude={longitude}
        />
      </View>
    </View>,
  ];



  const privateCards = [
    cards[0],
    cards[1],
    cards[2],
    // Card 1.5: Private Info (only for personal profile)
    <View style={styles.card}>
      <ScrollView
        style={{ flex: 1 }}
        contentContainerStyle={{ paddingBottom: 24 }}
        automaticallyAdjustKeyboardInsets={true}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="interactive"
        showsVerticalScrollIndicator={true}
        nestedScrollEnabled
      >
        <Text style={styles.heading}>Private Information</Text>
        
        {renderField("Street", "street")}
        {renderField("City", "city")}
        {renderField("State", "state")}
        {renderField("Zip Code", "zipCode")}
      </ScrollView>
    </View>,
    cards[3],
  ]

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaView
        style={styles.screen}
        edges={["top", "left", "right"]}
      >
        {!isEditing ? (
          <View style={{ flexDirection: isPersonal ? "row-reverse" : "row", paddingHorizontal: 24, paddingVertical: 6, gap: 12 }}>
            {!isPersonal && (
              <IconButton
                icon="arrow-back"
                onPress={router.back}
              />
            )}
            {isPersonal && (
              <IconButton
                icon="exit"
                onPress={handleSignOut}
              />
            )}
            {isPersonal && (
              <IconButton
                icon={"pencil"}
                onPress={startEditing}
              />
            )}
          </View>
        ) : (
          <View style={{ flexDirection: "row-reverse", paddingRight: 24, gap: 12 }}>
            <IconButton
              icon={"checkmark"}
              onPress={saveProfile}
            />
            <IconButton
              icon={"close"}
              onPress={cancelEditing}
            />
          </View>
        )}
        {/* Profile Header */}
        <View
          style={{
            flexDirection: "row",
            alignItems: "center",
            marginBottom: 24,
            marginHorizontal: 24,
          }}
        >
          {/* Profile Picture */}
          <View style={styles.profilePictureContainer}>
            <View style={styles.profilePicture} />
          </View>

          {/* Editable Profile Name */}
          {isEditing ? (
            <View style={{ flex: 1 }}>
              <CustomTextInput
                label=""
                value={draftProfile.name}
                onChangeText={(text) =>
                  updateField("name", text)
                }
                placeholder="Enter name"
                returnKeyType="done"
                onSubmitEditing={() => Keyboard.dismiss()}
              />
            </View>
          ) : (
            <Text style={[styles.heading, { flex: 1 }]}>
              {profile.name}
            </Text>
          )}
        </View>
        <Stepper
          step={activeIndex + 1}
          steps={isPersonal ? privateCards.length : cards.length}
          dontFillPrevious={true}
        />
        {/* Carousel */}
        <Carousel
          data={isPersonal ? privateCards : cards}
          style={{ flex: 1 }}
          onSnapToItem={(index) => {
            Keyboard.dismiss();
            setActiveIndex(index);
          }}
          renderItem={({ item }) => (
            <View style={{ flex: 1 }}>
              {item}
            </View>
          )}
        />
      </SafeAreaView>
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: colors.background,
  },

  profilePictureContainer: {
    position: "relative",
    width: 100,
    height: 100,
    marginRight: 16,
  },

  profilePicture: {
    width: 100,
    height: 100,
    borderRadius: 50,
    backgroundColor: colors.border,
  },

  heading: {
    fontSize: 24,
    fontWeight: "700",
    color: colors.primary,
  },

  subheading: {
    fontSize: 18,
    fontWeight: "500",
    color: colors.secondary,
  },

  card: {
    backgroundColor: colors.background,
    padding: 16,
    margin: 24,
    marginBottom: 56 + 32,
    borderRadius: 24,
    flex: 1,
    justifyContent: "space-between",
    ...shadowStyles,
  },

  map: {
    borderRadius: 8,
    flex: 1,
    marginTop: 8,
    overflow: 'hidden',
  },

  editableRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
});
