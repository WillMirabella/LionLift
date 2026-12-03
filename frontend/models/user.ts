export class User {
    id: number;
    firstName: string;
    lastName: string;
    phone: string;
    email: string;
    gender: string;
    description: string;
    gradYear: number;
    major: string;
    schedule: [number, number];
    address: string;
    longitude: number;
    latitude: number;
    preferredPayment: string;
    carId: string;

    constructor(id: number, firstName: string, lastName: string, phone: string, email: string, gender: string, description: string, gradYear: number, major: string, schedule: [number, number], address: string, longitude: number, latitude: number, preferredPayment: string, carId: string) {
        this.id = id;
        this.firstName = firstName;
        this.lastName = lastName;
        this.phone = phone;
        this.email = email;
        this.gender = gender;
        this.description = description;
        this.gradYear = gradYear;
        this.major = major;
        this.schedule = schedule;
        this.address = address;
        this.longitude = longitude;
        this.latitude = latitude;
        this.preferredPayment = preferredPayment;
        this.carId = carId;
    }
}