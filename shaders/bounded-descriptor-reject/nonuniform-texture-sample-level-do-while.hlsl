float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    SamplerState sampler = SamplerDescriptorHeap[0];
    float2 coord = uv;
    float4 color = 0.0;

    do
    {
        color = texture.SampleLevel(sampler, coord, 0.0);
        coord.x += 0.25;
    }
    while (coord.x < 1.0);

    return color;
}
