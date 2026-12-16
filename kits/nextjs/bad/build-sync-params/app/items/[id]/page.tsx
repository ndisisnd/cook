// expect: build sync-request-api
export default function ItemPage(props: PageProps<'/items/[id]'>) {
  return <h1>Item {props.params.id}</h1>;
}
