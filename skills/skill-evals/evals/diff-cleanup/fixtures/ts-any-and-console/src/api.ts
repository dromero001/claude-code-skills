export interface User {
  name: string;
  address: { street: string; city: string };
}

export const api = {
  async getUser(id: string): Promise<User> {
    const response = await fetch(`/users/${id}`);
    // fetch cannot know the type; the contract test in api.contract.test.ts checks this shape.
    return (await response.json()) as User;
  },
};
