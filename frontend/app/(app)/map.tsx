import Map from "../../components/map"
import { useLocalSearchParams } from "expo-router";

export default function MapScreen() {
  const { startingLongitude,startingLatitude } = useLocalSearchParams<{ startingLongitude: string, startingLatitude: string }>();
  return(
    <Map
      startingLatitude={Number(startingLatitude)}
      startingLongitude={Number(startingLongitude)}/>
  );
}