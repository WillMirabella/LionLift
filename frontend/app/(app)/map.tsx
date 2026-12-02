import Map from "../../components/map"
import { useLocalSearchParams } from "expo-router";

export default function MapScreen() {
  const { startingLongitude,startingLatitude } = useLocalSearchParams<{ startingLongitude: string, startingLatitude: string }>();
  
  if(!startingLongitude || !startingLatitude) {
    return(
    <Map
      startingLatitude={40.11533}
      startingLongitude={-75.11078}
      />
    );
  }
  return(
    <Map
      startingLatitude={Number(startingLatitude)}
      startingLongitude={Number(startingLongitude)}/>
  );
}