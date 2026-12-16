export default async function ItemPage(props: PageProps<'/items/[id]'>) {
  const { id } = await props.params;
  return <h1>Item {id}</h1>;
}
