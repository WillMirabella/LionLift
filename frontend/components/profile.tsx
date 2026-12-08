import {
  View,
  StyleSheet,
  Text,
  ScrollView,
  Keyboard,
  Alert,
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
import { signOut } from "../api/session";
import * as SecureStore from "expo-secure-store";
import RevealableLabeledText from "../components/revealable-text";
import { router } from "expo-router";
import Stepper from "../components/stepper";
import CustomTextInput from "../components/custom-text-input";
import IconButton from "../components/buttons/icon-button";
import Map from "../components/map";
import ProfilePicture from "../components/profile-picture";
import { getToken, getCar } from "../services/user-service";
import { NETWORK_ERROR, readJson } from "../services/api-errors";

// Forgets the login and goes back to sign in. Only changing the screen left
// the token in place, so the signed-in screens and routes still worked.
function handleSignOut() {
  try {
    SecureStore.deleteItemAsync("token").catch(() => {});
  } catch {
    // Secure storage isn't available on web; the token there is cleared by signOut
  }
  signOut();
}

type Props = {
  user?: {
    id?: string | number;
    first_name?: string;
    last_name?: string;
    phone?: string;
    email?: string;
    gender?: string;
    description?: string;
    grad_year?: string | number;
    major?: string;
    schedule?: unknown;
    preferred_payment?: string;
    car_id?: string | number;
    latitude?: number;
    longitude?: number;
    [key: string]: any;
  };
  isPersonal?: boolean;
};

export default function ProfileScreen({ user, isPersonal = false }: Props) {
  // Track the current carousel page
  const [activeIndex, setActiveIndex] = useState(0);
  // reference: https://docs.expo.dev/router/reference/url-parameters/
  //const { firstName, lastName, gender, description, gradYear, major, preferredPayment } = useLocalSearchParams<{ firstName: string, lastName: string, gender: string, description: string, gradYear: string, major: string, preferredPayment: string }>();
  //const { user, isPersonal } = useLocalSearchParams<{ user: string, isPersonal: string }>();

  const { id, first_name, last_name, phone, email, gender, description, grad_year, major, schedule, preferred_payment, car_id, latitude, longitude } = user ?? {};

  const API_URL = process.env.EXPO_PUBLIC_API_URL;

  // Track profile editing mode
  const [isEditing, setIsEditing] = useState(false);

  const [carData, setCarData] = useState<any>(null);

  const mapUserToProfile = (u: any = {}, c: any = null) => {
    const rawCar = Array.isArray(c) ? c[0] : (c?.car ?? c);

    return {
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
      zip: u.zip || "-",
      driver: Boolean(u.car_id),
      car_id: u.car_id ?? null,
      car_make: rawCar?.make ?? rawCar?.car_make ?? "-",
      car_model: rawCar?.model ?? rawCar?.car_model ?? "-",
      car_year: String(rawCar?.year ?? rawCar?.car_year ?? "2020"),
      car_color: rawCar?.color ?? rawCar?.car_color ?? "-",
      schedule_hours: u.schedule_hours || [null, null, null, null, null],
    };
  };

  // Profile information
  const [profile, setProfile] = useState(() => mapUserToProfile(user));
  const [profileUser, setProfileUser] = useState(user);

  // Temporary profile information while editing
  const [draftProfile, setDraftProfile] = useState(() => mapUserToProfile(user));

  useEffect(() => {
    setProfileUser(user);
  }, [user]);

  useEffect(() => {
    let isActive = true;

    if (isPersonal && user?.car_id) {
      getCar().then((data) => {
        if (isActive && data) {
          setCarData(data);
        }
      });
    }

    return () => {
      isActive = false;
    };
  }, [isPersonal, user?.car_id]);

  useEffect(() => {
    if (profileUser && !isEditing) {
      const mapped = mapUserToProfile(profileUser, carData);
      setProfile(mapped);
      setDraftProfile(mapped);
    }
  }, [profileUser, carData]);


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
          schedule: JSON.stringify(draftProfile.schedule_hours),
          schedule_hours: draftProfile.schedule_hours,
          street: cleanValue(draftProfile.street),
          city: cleanValue(draftProfile.city),
          state: cleanValue(draftProfile.state),
          zip: cleanValue(draftProfile.zip),
          driver: Boolean(car_id),
          car_id: draftProfile.car_id,
          car_make: draftProfile.car_make,
          car_model: draftProfile.car_model,
          car_year: draftProfile.car_year,
          car_color: draftProfile.car_color,
        }),
      });

      const updatedUser = await readJson(response);

      if (!response.ok) {
        console.error("Failed to update profile:", updatedUser);
        // Says why, instead of the Save button seeming to do nothing
        Alert.alert("Couldn't save your profile", updatedUser?.error ?? "Please try again.");
        return;
      }

      const savedCar = draftProfile.car_id
        ? {
            make: cleanValue(draftProfile.car_make),
            model: cleanValue(draftProfile.car_model),
            year: cleanValue(draftProfile.car_year),
            color: cleanValue(draftProfile.car_color),
          }
        : null;

      setCarData(savedCar);
      setProfileUser(updatedUser);
      const normalizedUser = mapUserToProfile(updatedUser, savedCar);
      setProfile(normalizedUser);
      setDraftProfile(normalizedUser);
      setIsEditing(false);
    } catch (err) {
      console.error("Network error updating profile:", err);
      Alert.alert("Couldn't save your profile", NETWORK_ERROR);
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

  // Shows someone else's contact info and records that you looked. Your own
  // has nothing to record, so it's left out and your info is shown right away.
  const revealPrivateFields = isPersonal ? undefined : async () => {
    let result;
    try {
      const token = await getToken();
      const response = await fetch(`${API_URL}/api/contacts/${id}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
      });
      result = await readJson(response);
    } catch {
      result = { error: NETWORK_ERROR };
    }
    // A refused reveal (a banned account, a deleted profile, no connection)
    // used to show "-" as if the person had no email or phone. It now says why
    // and throws, so the field stays hidden and can be tapped again.
    if (result.error) {
      Alert.alert("Couldn't show contact info", result.error);
      throw new Error(result.error);
    }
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
    } else if ((label == "Email" || label == "Phone Number") && !isPersonal) {
      // Someone else's contact info is hidden until revealed (and recorded);
      // your own is just shown
      return (
        <RevealableLabeledText
          label={label}
          value={revealedData[field as "email" | "phone"] ?? profile[field]}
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
              returnKeyType="default"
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
          value={revealedData.email ?? email}
          onReveal={revealPrivateFields}
        />
      </ScrollView>
    </View>,
    // Card 2: Schedule
    <View style={styles.card}>
      <View style={styles.map}>
        <ComplexSchedule isEditing={isEditing} schedule={draftProfile.schedule_hours} />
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
    // Card: Car Info (only for personal profile)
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
        {car_id == null ? (
          <Text style={styles.subheading}>You are not a driver</Text>
        ) : (
          <View>
            {renderField("Make", "car_make")}
            {renderField("Model", "car_model")}
            {renderField("Year", "car_year")}
            {renderField("Color", "car_color")}
          </View>
        )}
      </ScrollView>
    </View>,
    // Card: Private Info (only for personal profile)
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
        {renderField("Zip Code", "zip")}
      </ScrollView>
    </View>,
    cards[1],
    cards[2],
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
            <ProfilePicture userId={id} editable={isPersonal} />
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
