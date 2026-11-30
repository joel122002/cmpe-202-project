# React frontend

## Run locally

```powershell
cd frontend
npm install
npm run dev
```

The UI starts at `http://localhost:5173` and calls `http://localhost:8000/api/v1` by default. Set `VITE_API_URL` to use another API URL.

Set `VITE_GOOGLE_MAPS_API_KEY` locally to enable Google Places address autocomplete. Use a browser-restricted key and do not commit it.

Both new and edited host listings use Google suggestions in **Street address**. Selecting a suggestion fills the street, City, State, ZIP (including ZIP+4 when provided), and map coordinates. Fields remain editable; manual address changes clear the old coordinates. Manual entry still works when Google is unavailable. Hosts should check apartment/unit details and fill any fields Google omits.

Run the address mapping checks with `node --test src/address.test.js` from the frontend directory.

The host new/edit listing form supports multiple-photo upload, previews, removal, and Move earlier / Move later controls. Save the listing to persist the displayed order; the first photo becomes the cover. Saving is disabled until uploads finish, and individual upload failures are shown without discarding successful uploads. Customer search cards, host/admin listing cards, and the details page share a carousel that visits every saved photo. Details also show clickable thumbnails. Carousel controls do not navigate away from search cards.

Run all frontend logic checks with `node --test src/*.test.js`; run `npm run build` to verify the production bundle. Uploaded image paths resolve against the configured `VITE_API_URL`, while existing external photo URLs continue to work.

React Router owns the documented customer, host, and admin routes. Business rules remain in the backend.

The customer **My bookings** page uses `listingName` and `listingPhotoUrl` from each booking response to show the booked property and its first photo.

Customer search uses controlled searchable selects for city, state, and ZIP. Options come from approved listing addresses; state filters by city and ZIP filters by city/state, so invalid values cannot be submitted.

Check-in, check-out, and guest count are saved in tab-scoped `sessionStorage` and reused on the search and listing booking pages.
