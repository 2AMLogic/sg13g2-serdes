old, new, cell = $old, $new, $cell
a = RBA::Layout.new; a.read(old); b = RBA::Layout.new; b.read(new)
ca = a.cell(cell); cb = b.cell(cell)
tot = 0; n=0
la = {}; a.layer_infos.each { |i| la[[i.layer,i.datatype]] = a.layer(i) }
lb = {}; b.layer_infos.each { |i| lb[[i.layer,i.datatype]] = b.layer(i) }
(la.keys | lb.keys).sort.each do |k|
  ra = la[k] ? RBA::Region.new(ca.begin_shapes_rec(la[k])) : RBA::Region.new
  rb = lb[k] ? RBA::Region.new(cb.begin_shapes_rec(lb[k])) : RBA::Region.new
  x = (ra ^ rb); n += 1; tot += x.count
  puts "layer #{k[0]}/#{k[1]} xor_polygons=#{x.count} area_a=#{ra.area} area_b=#{rb.area}" if x.count>0 || false
end
puts "layers_compared=#{n} total_xor_polygons=#{tot} bbox_a=#{ca.bbox} bbox_b=#{cb.bbox}"
